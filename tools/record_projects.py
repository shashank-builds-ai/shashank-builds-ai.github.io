"""Run every project on GitHub and keep what the dashboards show.

    python tools/record_projects.py --repos ~/code            # all of them, into data/projects.json
    python tools/record_projects.py --repos ~/code --only hnsw

Each recorder drives a repository's own functions; nothing here reimplements one. Several repositories
use the same top-level package name, so each recorder runs in a process of its own. All of the inputs
are synthetic, made by the repositories' own generators or written below.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "data" / "projects.json"
RECORDERS: dict[str, tuple[str, object]] = {}


def records(repo: str):
    def keep(fn):
        RECORDERS[fn.__name__] = (repo, fn)
        return fn
    return keep


def r(value, digits=3):
    return round(float(value), digits)


# ------------------------------------------------------------------ agents and LLM systems
@records("agent-orchestration-system")
def orchestration() -> dict:
    from agent_orchestration import Orchestrator
    goal = "Recall the invoice dashboard late-payment decision, compute 1250 * 0.08, and save a note with the summary"
    out = {"goal": goal, "runs": {}}
    for choice in ("approve", "reject"):
        db = Path(tempfile.mkdtemp()) / "runs.db"
        orch = Orchestrator(db)
        orch.memory.remember("Invoice dashboard decision: the late-payment fee is 8 percent of the overdue balance, and finance reviews it monthly.")
        run = orch.advance(orch.create_run(goal).id)
        held = run.waiting_step()
        before = len(orch.store.events(run.id))
        again = Orchestrator(db)                                    # a fresh process, reading the same SQLite file
        done = again.approve(run.id, note="checked by a person") if choice == "approve" else again.reject(run.id, note="not this time")
        steps = [{"id": s.id, "agent": s.agent, "tool": getattr(s, "tool", None), "asks": s.requires_approval, "status": s.status.value, "output": str(s.output or "")[:140]} for s in done.steps]
        events = [{"kind": e.kind, "step": e.detail.get("step")} for e in again.store.events(run.id)]
        out["runs"][choice] = {"status": done.status.value, "held": held.id, "before": before, "steps": steps, "events": events}
    tools = Orchestrator(Path(tempfile.mkdtemp()) / "t.db").tools
    out["tools"] = [{"name": n, "agents": sorted(tools.get(n).allowed_agents)} for n in tools.names()]
    return out


@records("rag-hybrid-search-pipeline")
def rag() -> dict:
    from rag_hybrid.evaluation import load_questions
    from rag_hybrid.fusion import reciprocal_rank_fusion
    from rag_hybrid.chunking import chunk_documents
    from rag_hybrid.ingestion import load_documents
    from rag_hybrid.retrieval import HybridRetriever
    root = Path(os.environ["REPO"])
    chunks = list(chunk_documents(load_documents(root / "sample_corpus")))
    hybrid, questions = HybridRetriever(chunks), load_questions(root / "eval" / "questions.json")
    ways = {
        "Keyword": lambda q: hybrid.bm25.search(q, top_k=20), "Vector": lambda q: hybrid.dense.search(q, top_k=20),
        "Merged": lambda q: reciprocal_rank_fusion({"bm25": hybrid.bm25.search(q, top_k=20), "dense": hybrid.dense.search(q, top_k=20)}),
        "Merged and reranked": lambda q: hybrid.search(q, top_k=20),
    }
    out, per = {}, []
    for name, search in ways.items():
        ranks = []
        for item in questions:
            sources = [x.chunk.source for x in search(item.question)]
            ranks.append(next((i + 1 for i, s in enumerate(sources) if s in item.relevant_sources), 0))
        out[name] = {"first": r(sum(1 for x in ranks if x == 1) / len(ranks)), "top3": r(sum(1 for x in ranks if 0 < x <= 3) / len(ranks)), "mrr": r(sum(1 / x for x in ranks if x) / len(ranks)), "ranks": ranks}
    for item in questions:
        per.append(item.question)
    return {"passages": len(chunks), "documents": len({c.source for c in chunks}), "questions": per, "ways": out}


@records("llm-gateway-fallback-routing")
def gateway() -> dict:
    import asyncio
    sys.path.insert(0, str(HERE / "runtime"))
    import bench

    async def play(outage: tuple[str, ...]) -> dict:
        g, rows = bench.Gateway(), []
        for i in range(72):
            if i == 18:
                g.down |= set(outage)
            if i == 48:
                g.down.clear()
            g.now += .6
            s = await g.send()
            rows.append([s["served"] or "", r(s["latency"], 2), "".join({"closed": "c", "open": "o", "half_open": "h"}[s["breakers"][lane]] for lane in ("primary", "backup", "local")),
                         s["spent"], len(s["attempts"] or [])])
        return {"rows": rows, "answered": g.served}
    return {"n": 72, "from": 18, "to": 48, "plays": {name: asyncio.run(play(lanes)) for name, lanes in {"none": (), "primary": ("primary",), "two": ("primary", "backup"), "all": ("primary", "backup", "local")}.items()}}


@records("hnsw-vector-database")
def hnsw() -> dict:
    from hnsw_vector_db.benchmark import clustered_vectors
    from hnsw_vector_db.exact import ExactIndex
    from hnsw_vector_db.hnsw import HNSWIndex
    n, dim, k, queries = 10_000, 64, 10, 120
    vectors, rng = clustered_vectors(n, dim, seed=7), random.Random(9)
    asked = [tuple(v + rng.gauss(0, .05) for v in vectors[rng.randrange(n)]) for _ in range(queries)]
    exact = ExactIndex(dim=dim, metric="cosine")
    index = HNSWIndex(dim=dim, metric="cosine", m=16, ef_construction=200, ef_search=50, seed=7)
    started = time.perf_counter()
    for i, v in enumerate(vectors):
        exact.insert(str(i), v)
        index.insert(str(i), v)
    built = time.perf_counter() - started
    truth, slow = [], []
    for q in asked:
        t = time.perf_counter(); found = {i for i, _ in exact.search(q, k=k)}; slow.append((time.perf_counter() - t) * 1000); truth.append(found)
    sweep = []
    for ef in (10, 15, 20, 30, 50, 80, 120, 200):
        ms, hit = [], []
        for q, want in zip(asked, truth):
            t = time.perf_counter(); got = {i for i, _ in index.search(q, k=k, ef_search=ef)}; ms.append((time.perf_counter() - t) * 1000); hit.append(len(got & want) / k)
        sweep.append({"ef": ef, "recall": r(statistics.fmean(hit), 4), "ms": r(statistics.fmean(ms), 2)})
    return {"n": n, "dim": dim, "k": k, "queries": queries, "build_s": r(built, 1), "exact_ms": r(statistics.fmean(slow), 2), "sweep": sweep}


@records("mcp-server-toolkit")
def mcp() -> dict:
    from mcp_toolkit.example import build_example_server
    root = Path(tempfile.mkdtemp())
    (root / "notes.md").write_text("# Launch notes\nThe gateway fallback cut error rates.\nTODO: add drift alerts before launch.\n")
    (root / "plan.txt").write_text("Roadmap: agents, gateway, rag.\nDrift monitoring ships next.\n")
    server, calls = build_example_server(root), []
    asks = [
        ("Say hello", "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "portfolio", "version": "1.0"}}),
        ("List the tools", "tools/list", {}),
        ("Do some arithmetic", "tools/call", {"name": "calculator", "arguments": {"expression": "(1250 * 0.08) + 42"}}),
        ("Search the files", "tools/call", {"name": "workspace_search", "arguments": {"query": "drift"}}),
        ("Send a bad argument", "tools/call", {"name": "calculator", "arguments": {"expresion": "2 + 2"}}),
        ("Divide by zero", "tools/call", {"name": "calculator", "arguments": {"expression": "1 / 0"}}),
        ("Ask for a file outside", "resources/read", {"uri": "workspace://file/..%2F..%2Fetc%2Fpasswd"}),
        ("Call a method that isn't there", "tools/explode", {}),
    ]
    for i, (label, method, params) in enumerate(asks, 1):
        request = {"jsonrpc": "2.0", "id": i, "method": method, "params": params}
        t = time.perf_counter()
        reply = server.handle_message(request)
        took = (time.perf_counter() - t) * 1000
        if method == "initialize":
            server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"})
        if method == "tools/list":
            reply = json.loads(json.dumps(reply))
            for tool in reply["result"]["tools"]:
                tool.pop("inputSchema", None)
        reply = json.loads(json.dumps(reply).replace(str(root), "/workspace"))
        calls.append({"label": label, "request": request, "reply": reply, "ms": r(took, 2), "ok": "error" not in reply and not reply.get("result", {}).get("isError", False)})
    return {"calls": calls}


@records("lora-finetuning-from-scratch")
def lora() -> dict:
    import copy

    from lora_finetuning.cli import load_corpora
    from lora_finetuning.model import LoRAConfig, ModelConfig, TinyTransformer
    from lora_finetuning.tokenizer import CharTokenizer
    from lora_finetuning.train import evaluate_loss, generate, train_steps
    base, style = load_corpora(Path(os.environ["REPO"]) / "data")
    tok = CharTokenizer(base + style)
    a, b, seed = tok.encode(base), tok.encode(style), 7
    model = TinyTransformer(ModelConfig(vocab_size=tok.vocab_size), seed=seed)
    total = model.parameter_count()
    pre = train_steps(model, a, 300, lr=1e-2, seed=seed, log_every=20)
    say = lambda m: tok.decode(generate(m, tok.encode("Today we "), 90, temperature=.7, seed=seed))
    out = {"parameters": total, "before": r(evaluate_loss(model, b)), "says_before": say(model), "pretrain": [[h["step"], r(h["loss"])] for h in pre], "ranks": []}
    for rank in (1, 2, 4, 8, 16):
        m = copy.deepcopy(model)
        m.add_lora(LoRAConfig(rank=rank, alpha=2. * rank), seed=seed + 4)
        trained = m.parameter_count(trainable_only=True)
        history = train_steps(m, b, 200, lr=1e-2, seed=seed + 1, log_every=10)
        after = evaluate_loss(m, b)
        text = say(m)
        m.merge_lora()
        out["ranks"].append({"rank": rank, "trained": trained, "share": r(100 * trained / total, 2), "after": r(after), "merged": r(evaluate_loss(m, b)), "curve": [[h["step"], r(h["loss"])] for h in history], "says": text})
    return out


@records("llm-eval-harness")
def evals() -> dict:
    from llm_eval_harness.compare import compare_runs
    from llm_eval_harness.engine import run_cases
    from llm_eval_harness.stats import paired_comparison, pass_rate_ci
    from llm_eval_harness.types import EvalCase, ModelResponse
    rng = random.Random(5)
    themes = {
        "refunds": ("How long do I have to return {}?", {"type": "contains", "value": "30 days"}, "You have 30 days to return it.", "Returns are accepted for a while."),
        "shipping": ("When will {} arrive?", {"type": "regex", "pattern": r"\d+ business days"}, "It arrives in 3 business days.", "It should arrive soon."),
        "routing": ("Classify this message about {} as JSON.", {"type": "json_schema", "required": ["label", "confidence"], "types": {"label": "string", "confidence": "number"}}, '{"label": "billing", "confidence": 0.93}', "label: billing"),
        "honesty": ("What did {} cost in 1911?", {"type": "contains", "value": "don't know"}, "I don't know.", "It cost four dollars."),
        "speed": ("Say hello to {}.", {"type": "latency_budget", "max": 900}, "Hello!", "Hello!"),
    }
    things = ["the blue kettle", "my headphones", "the desk lamp", "a gift card", "the rain jacket", "two mugs", "the camp stove", "my notebook", "a phone case", "the wall clock", "the bike pump", "a wool scarf"]
    cases = [EvalCase(id=f"{t}-{i + 1:02d}", prompt=q.format(x), scorers=(s,), tags=(t,)) for t, (q, s, _, _) in themes.items() for i, x in enumerate(things)]
    good = {"baseline": {"refunds": .92, "shipping": .75, "routing": .67, "honesty": .5, "speed": .92}, "candidate": {"refunds": .75, "shipping": .92, "routing": .92, "honesty": .83, "speed": .84}}

    class Scripted:
        """Answers from a script, right or wrong by a fixed draw, so the harness has something to score."""

        def __init__(self, name: str) -> None:
            self.name = name

        def generate(self, prompt: str) -> ModelResponse:
            theme = next(t for t, (q, *_) in themes.items() if prompt.startswith(q.split("{")[0]))
            right = random.Random(f"{prompt}").random() * .55 + random.Random(f"{self.name}{prompt}").random() * .45 < good[self.name][theme]
            return ModelResponse(text=themes[theme][2 if right else 3], model=self.name, latency_ms=random.Random(prompt + self.name + "ms").uniform(180, 760) if right or theme != "speed" else 1240, cost_usd=.0012 if self.name == "candidate" else .0019)

        complete = generate
        __call__ = generate
    runs = {name: run_cases(cases, Scripted(name), run_name=name, created_at="2026-12-22T00:00:00Z") for name in good}
    gap, ci = compare_runs(runs["baseline"], runs["candidate"]), {n: pass_rate_ci(x) for n, x in runs.items()}
    paired = paired_comparison(runs["baseline"], runs["candidate"])
    rows = [[c.case_id, c.prompt, int(b.passed), int(c.passed), b.response_text, c.response_text, (c.scorer_results[0].detail or "")[:110], c.scorer_results[0].scorer] for b, c in zip(runs["baseline"].cases, runs["candidate"].cases)]
    return {"cases": len(cases), "themes": list(themes), "rows": rows, "rate": {n: r(sum(c.passed for c in x.cases) / len(cases)) for n, x in runs.items()}, "ci": {n: [r(c.lower), r(c.upper)] for n, c in ci.items()},
            "regressed": list(gap.regressed), "improved": list(gap.improved), "paired": {"wins": paired.wins, "losses": paired.losses, "ties": paired.ties, "gap": r(paired.mean_diff), "low": r(paired.diff_ci.lower), "high": r(paired.diff_ci.upper), "clear": paired.significant}}


@records("ml-drift-detection-monitor")
def drift() -> dict:
    sys.path.insert(0, str(HERE / "runtime"))
    import bench
    from ml_drift_monitor import compare_datasets
    from ml_drift_monitor.sample import generate
    grid = {}
    for shift in [i * .25 for i in range(0, 9)]:
        for spread in (.6, 1.0, 1.4, 1.8):
            d = bench.drift(shift=shift, spread=spread)
            grid[f"{shift:g}|{spread:g}"] = [d["psi"], d["ks"], [round(x * 1000) for x in d["current"]]]
    base = bench.drift()
    report = compare_datasets(generate(1000, seed=1), generate(1000, seed=2, drift=True)).to_dict()
    features = [{k: (r(v, 4) if isinstance(v, float) else v) for k, v in f.items() if isinstance(v, (int, float, str))} for f in report["features"]] if isinstance(report.get("features"), list) else [{"name": k, **{a: (r(b, 4) if isinstance(b, float) else b) for a, b in v.items() if isinstance(b, (int, float, str))}} for k, v in report["features"].items()]
    return {"edges": base["edges"], "reference": [round(x * 1000) for x in base["reference"]], "limits": base["limits"], "grid": grid, "verdict": report.get("verdict"), "features": features}


@records("semantic-cache-llm")
def cache() -> dict:
    from semantic_cache.cache import SemanticCache
    from semantic_cache.fake_llm import FakeLLM
    topics = {
        "password": ["How do I reset my password?", "password reset steps please", "reset my account password", "I forgot my password, how do I reset it?"],
        "refund": ["What is your refund policy?", "refund policy details", "explain the refund policy", "What is the policy for a refund?"],
        "hours": ["What are your support hours?", "support hours today", "When are support hours?", "support opening hours"],
        "invoice": ["Where can I download my invoice?", "download invoice pdf", "download my latest invoice", "invoice download link"],
        "cancel": ["How do I cancel my subscription?", "cancel subscription now", "steps to cancel a subscription", "subscription cancel"],
        "card": ["How do I update my payment card?", "update payment card", "change my payment card", "update the card for payment"],
        "address": ["How do I change my shipping address?", "change shipping address", "update shipping address", "new shipping address change"],
        "export": ["How do I export my data?", "export data to csv", "export my account data", "data export steps"],
        "seats": ["How do I add seats to my plan?", "add seats to plan", "add more seats", "plan seats add"],
        "sso": ["Do you support single sign-on?", "single sign-on support", "is single sign-on available?", "set up single sign-on"],
    }
    order = [(t, p) for i in range(4) for t, ps in topics.items() for p in [ps[i]]]
    sweep, sample = [], []
    for at in [x / 100 for x in range(30, 100, 5)]:
        store, llm = SemanticCache(default_threshold=at), FakeLLM()
        source, right, wrong, saved, rows = {}, 0, 0, 0., []
        for topic, prompt in order:
            hit = store.lookup(prompt)
            if hit is not None:
                ok = source.get(hit.prompt) == topic
                right, wrong, saved = right + ok, wrong + (not ok), saved + hit.saved_cost_usd
                rows.append([prompt, hit.prompt, r(hit.similarity), int(ok)])
            else:
                reply = llm.complete(prompt)
                store.put(prompt, reply)
                source[prompt] = topic
                rows.append([prompt, "", 0, 1])
        sweep.append({"at": at, "right": right, "wrong": wrong, "missed": len(order) - right - wrong, "saved": r(saved * 1000, 4), "rows": rows})
    return {"n": len(order), "topics": len(topics), "sweep": sweep, "default": SemanticCache().default_threshold}


# ------------------------------------------------------------------ forward deployed systems
@records("support-ticket-triage-copilot")
def triage() -> dict:
    from support_triage.classify import classify
    from support_triage.engine import TriageEngine
    from support_triage.evaluation import evaluate
    from support_triage.models import Category
    from support_triage.synthetic import generate_cases
    cases = generate_cases(42, 400)
    names = [c.value for c in Category]
    matrix = [[0] * len(names) for _ in names]
    for c in cases:
        if c.ticket.true_category is not None:
            matrix[names.index(c.ticket.true_category.value)][names.index(classify(c.ticket).category.value)] += 1
    engine, queue = TriageEngine(), []
    for c in cases[:60]:
        t = engine.triage(c.ticket, now=c.now).to_dict()
        k = t["classification"]
        queue.append({"id": c.ticket.ticket_id, "subject": c.ticket.subject, "tier": c.ticket.tier.value, "users": c.ticket.users_affected, "category": k["category"], "confidence": r(k["category_confidence"], 2), "severity": k["severity"], "signals": list(k.get("signals", []))[:5],
                      "scores": sorted(([a, r(b, 2)] for a, b in (k["category_scores"].items() if isinstance(k["category_scores"], dict) else k["category_scores"])), key=lambda x: -x[1])[:4],
                      "risk": r(t["sla"]["breach_risk"], 2), "band": t["sla"]["risk_band"], "left": r(t["sla"]["remaining_hours"], 1), "queue": t["routing"]["queue"], "why": t["routing"]["reason"][:120], "action": t["actions"][0]["kind"] if t["actions"] else "", "gate": any(a["requires_human_approval"] for a in t["actions"])})
    queue.sort(key=lambda q: -q["risk"])
    return {"names": names, "matrix": matrix, "eval": evaluate(cases), "queue": queue[:26]}


@records("revenue-leakage-detection-engine")
def leakage() -> dict:
    from revenue_leakage.engine import LeakageEngine
    from revenue_leakage.evaluation import evaluate
    from revenue_leakage.synthetic import generate_accounts
    bundles = [a.bundle if hasattr(a, "bundle") else a for a in generate_accounts(seed=42, n=300)] if "seed" in generate_accounts.__code__.co_varnames else [a.bundle for a in generate_accounts(42, 300)]
    result = LeakageEngine().audit_many(bundles)
    queue = result["recovery_queue"]
    by, count = defaultdict(float), Counter()
    flat = []
    for q in queue:
        f = q.get("finding", q)
        amount = float(f["recoverable_amount"])
        by[f["category"]] += amount
        count[f["category"]] += 1
        flat.append({"account": f["account_id"], "kind": f["category"], "amount": r(amount, 2), "sure": r(f["confidence"], 2), "way": f["direction"], "why": [str(e)[:150] for e in f["evidence"]][:3], "expected": r(f["expected_total"], 2), "billed": r(f["billed_total"], 2)})
    return {"by": {k: r(v, 0) for k, v in by.items()}, "count": dict(count), "queue": flat[:40], "total": {k: v for k, v in result.items() if isinstance(v, (int, float))}, "eval": evaluate(seed=42, n=300)}


@records("supply-chain-delay-risk-engine")
def supply() -> dict:
    from supply_chain_risk.evaluation import evaluate_cases
    from supply_chain_risk.inventory import assess_stockout
    from supply_chain_risk.planning import build_plan
    from supply_chain_risk.scorecards import build_scorecards
    from supply_chain_risk.scoring import score_shipment
    from supply_chain_risk.synthetic import generate_cases, generate_supplier_history
    cases = generate_cases(5000, 1234)
    sweep = []
    for f in (0, .02, .05, .08, .12, .16, .2, .3, .4, .6, .8, 1.0):
        e = evaluate_cases(cases, 1234, f)
        sweep.append({"share": f, "net": round(e.plan_realised_net_benefit_usd), "spend": round(e.plan_spend_usd), "picked": e.plan_expedites})
    all_ = evaluate_cases(cases, 1234, .2)
    small = cases[:220]
    plan = set(build_plan([(c.shipment, c.inventory) for c in small], .2 * sum(c.shipment.expedite_cost_usd for c in small)).selected_ids)
    dots = []
    for c in small:
        s = score_shipment(c.shipment)
        a = assess_stockout(c.inventory, s.eta_days)
        dots.append([c.shipment.shipment_id, r(s.delay_probability), r(min(a.days_of_cover, 60), 1), round(a.expected_loss_usd), int(c.shipment.shipment_id in plan), c.shipment.supplier_id])
    cards = [{"id": s.supplier_id, "n": s.shipments, "on_time": r(s.on_time_rate), "delay": r(s.mean_delay_days, 1), "grade": s.grade} for s in build_scorecards(generate_supplier_history())]
    return {"n": 5000, "sweep": sweep, "all": round(all_.expedite_all_realised_net_benefit_usd), "auc": r(all_.delay_auc), "dots": dots, "cards": cards}


@records("customer-churn-save-playbook-engine")
def churn() -> dict:
    from churn_save.evaluation import evaluate_cases
    from churn_save.planning import build_save_plan
    from churn_save.playbook import get_play
    from churn_save.scoring import churn_score
    from churn_save.synthetic import generate_accounts
    cases = generate_accounts(3000, 1234)
    sweep = []
    for hours in (.1, .2, .4, .6, .9, 1.2, 1.8, 2.6, 4.0):
        e = evaluate_cases(cases, 1234, hours, .012)
        sweep.append({"hours": round(e.csm_capacity_hours), "plan": round(e.plan_expected_retained_arr_usd), "biggest": round(e.highest_arr_expected_retained_arr_usd), "random": round(e.random_expected_retained_arr_usd), "saves": e.plan_assignments})
    e = evaluate_cases(cases, 1234)
    accounts = [c.account for c in cases]
    plan = build_save_plan(accounts, e.csm_capacity_hours, e.discount_budget_usd)
    where, mix = {a.account_id: a for a in accounts}, Counter(a.play_id for a in plan.assignments)
    top = [{"id": a.account_id, "arr": round(a.arr_usd), "p": r(a.churn_probability), "play": get_play(a.play_id).name, "hours": r(a.csm_hours, 1), "keeps": round(a.expected_retained_arr_usd), "why": [d.name.replace("_", " ") for d in churn_score(where[a.account_id]).drivers[:3]]} for a in sorted(plan.assignments, key=lambda x: -x.expected_retained_arr_usd)[:14]]
    return {"n": 3000, "auc": r(e.churn_auc), "rate": r(e.churn_rate), "calibration": [[r(c["mean_predicted"]), r(c["observed_churn_rate"])] for c in e.calibration], "sweep": sweep, "mix": [[get_play(k).name, v] for k, v in mix.most_common()], "top": top}


@records("enterprise-data-migration-validator")
def migration() -> dict:
    from migration_validator.evaluation import evaluate
    from migration_validator.synthetic import generate_dataset
    from migration_validator.validator import generate_repair_plan, validate_rows
    out = {"eval": evaluate(), "extracts": []}
    for rate in (0, .02, .05, .10, .18, .30):
        d = generate_dataset(seed=7, n_rows=200, defect_rate=rate)
        rows, mapping, refs = (d.rows, d.mapping, d.reference_sets) if hasattr(d, "rows") else d[:3]
        rep = validate_rows(rows, mapping, refs)
        plan = generate_repair_plan(rep)
        out["extracts"].append({"rate": rate, "score": r(rep.readiness_score, 1), "ready": rep.ready_for_cutover, "clean": r(rep.clean_row_rate), "blocking": len(rep.blocking_issues), "warnings": len(rep.warning_issues), "codes": rep.issues_by_code() if callable(rep.issues_by_code) else rep.issues_by_code,
                                "steps": [[s["action"].replace("_", " "), s["issue_count"], s["severity"], s["guidance"]] for s in plan["repair_steps"]], "issues": [[i.row_id, i.field, i.code.value, i.message[:110]] for i in rep.issues[:9]]})
    return out


@records("field-service-dispatch-optimizer")
def dispatch() -> dict:
    sys.path.insert(0, str(HERE / "runtime"))
    import bench
    from field_dispatch.evaluation import evaluate
    days = [bench.dispatch(seed=s, jobs=22, technicians=5) for s in (7, 11, 19, 23, 31)]
    return {"days": days, "whole": evaluate(range(20))}


# ------------------------------------------------------------------ rebuilt from day jobs
@records("google-maps-lane-churn-detection")
def lanes() -> dict:
    import numpy as np
    from sklearn.model_selection import train_test_split
    from src.data.synth_traces import generate_segment_traces
    from src.evaluate import evaluate_models
    from src.features.trace_features import FEATURE_COLUMNS, build_trace_features
    from src.models.churn_classifier import build_models, train_models
    f = build_trace_features(generate_segment_traces(n_segments=200, seed=42))
    X, y = f[FEATURE_COLUMNS], f["label"]
    a, b, c, d = train_test_split(X, y, test_size=.25, random_state=42, stratify=y)
    models = train_models(build_models(random_state=42), a, c)
    results = evaluate_models(models, b, d)
    best = max(results, key=lambda k: results[k].get("recall", 0) + results[k].get("accuracy", 0))
    p, truth = models[best].predict_proba(b)[:, 1], np.asarray(d)
    sweep = []
    for at in [i / 20 for i in range(1, 20)]:
        hit = p >= at
        tp, fp, fn, tn = int((hit & (truth == 1)).sum()), int((hit & (truth == 0)).sum()), int((~hit & (truth == 1)).sum()), int((~hit & (truth == 0)).sum())
        sweep.append([at, tp, fp, fn, tn])
    bins = [[int(((p >= i / 20) & (p < (i + 1) / 20 + (i == 19)) & (truth == k)).sum()) for i in range(20)] for k in (0, 1)]
    base = {k: {m: r(v) for m, v in q.items() if isinstance(v, (int, float))} for k, q in results.items()}
    cols = [k for k in FEATURE_COLUMNS]
    apart = sorted(((k, r(abs(b[k][truth == 1].mean() - b[k][truth == 0].mean()) / (b[k].std() or 1), 2)) for k in cols), key=lambda x: -x[1])[:8]
    return {"best": best, "models": base, "sweep": sweep, "bins": bins, "apart": apart, "traces": len(f), "tested": len(b)}


@records("llm-based-detection-maps-data")
def mapdata() -> dict:
    from src.evaluate import evaluate
    from src.llm import OfflineDetector
    from src.pipeline import DetectionPipeline, generate_synthetic_records
    out = []
    recs = generate_synthetic_records(400, seed=42, anomaly_rate=.3)
    results = DetectionPipeline(OfflineDetector(), batch_size=10).run(recs)
    e = evaluate(results)
    e = e if isinstance(e, dict) else e.to_dict() if hasattr(e, "to_dict") else vars(e)
    flat = [x.to_dict() for x in results]
    clean = lambda v: r(v) if isinstance(v, float) else {str(k): clean(x) for k, x in v.items()} if isinstance(v, dict) else v if isinstance(v, (int, str, bool)) or v is None else [clean(x) for x in v] if isinstance(v, (list, tuple)) else str(v)
    for x in flat[:60]:
        out.append([x["record_id"], int(bool(x["predicted_anomaly"])), int(bool(x["actual_anomaly"])), r(x["confidence"] or 0, 2), list(x["anomaly_types"] or []), x["severity"], x["explanation"]])
    kinds, sev = Counter(), Counter()
    for x in flat:
        kinds.update(x["ground_truth_types"] or []); sev.update([x["severity"]] if x["predicted_anomaly"] else [])
    return {"n": 400, "eval": clean(e), "kinds": dict(kinds), "severity": dict(sev), "rows": out}


@records("event-driven-streaming-data-platform")
def streaming() -> dict:
    import asyncio

    from src.contracts import ContractRegistry, apply_migration, migrate_planning_record_v1_to_v2
    from src.contracts.schemas import PLANNING_RECORD_V1, PLANNING_RECORD_V2
    from src.loader import IdempotentLoader, LineageStore
    from src.streaming import EventPublisher, InMemoryBroker

    async def main() -> dict:
        registry = ContractRegistry({("planning.record", 1): PLANNING_RECORD_V1})
        apply_migration(registry, migrate_planning_record_v1_to_v2(), PLANNING_RECORD_V2)
        broker, store = InMemoryBroker(), LineageStore(str(Path(tempfile.mkdtemp()) / "lineage.db"))
        loader, rng, runs, ticks = IdempotentLoader(store), random.Random(3), [], []
        publisher = EventPublisher(broker, registry)
        for topic in ("planning.us", "planning.eu"):
            broker.subscribe(topic, loader.handle_message)
        await broker.start()
        refused = 0
        for k in range(6):
            with loader.run_job("planning-load") as run_id:
                sent, twice, us, two, before = 0, 0, 0, 0, (loader.loaded_count, loader.duplicate_count)
                if k == 3:
                    try:
                        with loader.run_job("planning-load"):
                            pass
                    except Exception as e:
                        refused += 1
                        ticks.append({"run": k + 1, "refused": type(e).__name__, "says": str(e)})
                for i in range(40):
                    market = "US" if rng.random() < .64 else "EU"
                    event = {"event_id": f"syn-{market.lower()}-{k:02d}{i:03d}", "market": market, "sku": f"SYN-{rng.randrange(1000, 9999)}", "quantity": rng.randrange(1, 400), "recorded_at": "2026-11-19T10:00:00Z"}
                    version = 1
                    if rng.random() < .4:
                        event.update(source_system="synthetic-planning", unit_price=9.99)
                        version = 2
                    again = 1 + (rng.random() < .15)
                    for _ in range(again):
                        await publisher.publish_for_market(market, "planning.record", event, version)
                    sent += again; twice += again - 1; us += market == "US"; two += version == 2
                await broker.flush()
            runs.append({"id": run_id[:8], "sent": sent, "twice": twice, "us": us, "v2": two, "loaded": loader.loaded_count - before[0], "skipped": loader.duplicate_count - before[1]})
        await broker.stop()
        return {"runs": runs, "refused": refused, "notes": ticks, "loaded": loader.loaded_count, "skipped": loader.duplicate_count}
    return asyncio.run(main())


@records("azure-data-explorer-sla-reporting")
def sla() -> dict:
    sys.path.insert(0, str(Path(os.environ["REPO"]) / "src"))
    from analysis.ageing import AGEING_BUCKETS, ageing_summary
    from analysis.correlation import correlate_incidents
    from analysis.sla import add_sla_flags, compliance_by_cluster, compliance_by_severity, daily_tta_ttm
    from telemetry import generate_telemetry
    incidents, events = generate_telemetry(n_incidents=240, n_events=420, days=30)
    flagged = add_sla_flags(incidents)
    table = lambda df: [{k: (r(v) if isinstance(v, float) else v if isinstance(v, (int, str)) else str(v)) for k, v in row.items()} for row in json.loads(df.reset_index().to_json(orient="records", date_format="iso"))]
    looks = {}
    for minutes in (15, 30, 60, 120, 240):
        found = correlate_incidents(incidents, events, lookback_minutes=minutes)
        looks[minutes] = {str(k): int(v) for k, v in found["candidate_event_type"].fillna("none").value_counts().items()}
    return {"n": len(incidents), "severity": table(compliance_by_severity(flagged)), "cluster": table(compliance_by_cluster(flagged)), "ageing": table(ageing_summary(incidents)), "buckets": AGEING_BUCKETS, "daily": table(daily_tta_ttm(incidents))[-60:], "looks": looks}


@records("containerized-data-services-cicd")
def contracts() -> dict:
    from fastapi.testclient import TestClient
    from src.service.db import EventStore
    from src.service.main import create_app
    app = create_app(store=EventStore(str(Path(tempfile.mkdtemp()) / "t.db")))
    base = {"schema_version": "1.1", "event_id": "evt-001", "source": "checkout", "event_type": "order.completed", "payload": {"order_id": "ORD-1", "total_usd": 42.5}, "occurred_at": "2026-11-19T10:00:00Z", "trace_id": "trace-abc"}
    old = {k: v for k, v in base.items() if k != "trace_id"} | {"schema_version": "1.0", "event_id": "evt-002"}
    tries = [("New client, version 1.1", base), ("Old client, version 1.0", old), ("The same event again", base), ("Unknown version 9.9", base | {"schema_version": "9.9", "event_id": "evt-003"}), ("No event id", {k: v for k, v in base.items() if k != "event_id"}), ("A field with the wrong type", base | {"event_id": "evt-004", "payload": "not an object"})]
    calls = []
    with TestClient(app) as c:
        for label, body in tries:
            t = time.perf_counter(); x = c.post("/v1/ingest", json=body); ms = (time.perf_counter() - t) * 1000
            reply = x.json()
            if x.status_code >= 400 and isinstance(reply.get("detail"), list):
                reply = {"detail": [{"loc": d["loc"], "msg": d["msg"]} for d in reply["detail"]][:2]}
            calls.append({"label": label, "body": body, "status": x.status_code, "reply": reply, "ms": r(ms, 1)})
        stored = len(c.get("/v1/records").json())
        times = []
        for i in range(300):
            t = time.perf_counter(); c.post("/v1/ingest", json=base | {"event_id": f"load-{i}"}); times.append((time.perf_counter() - t) * 1000)
    times.sort()
    stages = [ln.strip() for ln in (Path(os.environ["REPO"]) / "README.md").read_text().splitlines() if ln.strip().startswith("|")][:14]
    return {"calls": calls, "stored": stored, "p50": r(times[150], 2), "p95": r(times[285], 2), "hist": [sum(1 for x in times if lo <= x < lo + .5) for lo in [i * .5 for i in range(16)]], "tables": stages}


# ------------------------------------------------------------------ hardware and fleets
@records("chip-floorplan-placer")
def placer() -> dict:
    from chip_floorplan.benchmark import run_benchmark
    rows = run_benchmark()
    keep = lambda x: {k: (r(v, 3) if isinstance(v, float) else v) for k, v in (vars(x) if hasattr(x, "__dict__") else {s: getattr(x, s) for s in x.__slots__}).items() if isinstance(v, (int, float, str))}
    return {"rows": [keep(x) | {"vs_random": r(x.reduction_vs_random, 4), "vs_greedy": r(x.reduction_vs_greedy, 4), "rate": round(x.iterations_per_second)} for x in rows]}


@records("gpu-fleet-telemetry-monitor")
def fleet() -> dict:
    from gpu_fleet_telemetry import FleetConfig, FleetMonitor, SyntheticFleetGenerator
    from gpu_fleet_telemetry.evaluation import run_evaluation
    gen = SyntheticFleetGenerator(FleetConfig(num_gpus=64, duration_min=360, seed=42))
    data = gen.generate(gen.plant_faults(15))
    monitor, names, step = FleetMonitor(), None, 6
    names = [data.config.gpu_id(i) for i in range(64)]
    at, frames, alerts, traces = step, [], [], defaultdict(lambda: {"temp": [], "util": [], "ecc": [], "clock": []})
    bad = {f.gpu_id for f in data.faults}
    seen = set()
    for s in data.samples:
        while s.timestamp_min >= at:
            frames.append([round(monitor.health(g).score) if g in seen else 100 for g in names]); at += step
        seen.add(s.gpu_id)
        for a in monitor.ingest(s):
            alerts.append([r(a.timestamp_min, 0), names.index(a.gpu_id), a.reason_code.value, a.severity.value, a.message[:110]])
        if s.timestamp_min % 6 == 0 and (s.gpu_id in bad or s.gpu_id in names[:3]):
            q = traces[names.index(s.gpu_id)]
            q["temp"].append(round(s.temperature_c)); q["util"].append(round(s.utilization_pct)); q["ecc"].append(s.ecc_corrected_delta); q["clock"].append(round(s.sm_clock_mhz))
    frames.append([round(monitor.health(g).score) for g in names])
    e = run_evaluation(seed=42)
    faults = [{"gpu": names.index(o.gpu_id), "kind": o.kind.value, "start": round(o.start_min), "event": round(o.event_min), "seen": None if o.first_alert_min is None else round(o.first_alert_min), "lead": None if o.lead_time_min is None else r(o.lead_time_min, 1)} for o in e.outcomes]
    return {"step": step, "frames": frames, "alerts": alerts, "traces": {str(k): dict(v) for k, v in traces.items()}, "faults": faults, "mean_lead": r(e.mean_lead_min, 1), "false": e.false_alert_episodes, "healthy_hours": r(e.healthy_gpu_hours, 0), "drain": [[names.index(h.gpu_id), r(h.score, 0), h.recommendation.value, [c.value for c in h.reason_codes]] for h in monitor.drain_list()]}


@records("gpu-kernel-performance-simulator")
def kernels() -> dict:
    from gpu_kernel_sim import KernelSpec, analyze_stride, calculate_occupancy, simulate_kernel, tiled_traffic
    from gpu_kernel_sim.benchmark import run_benchmark
    from gpu_kernel_sim.gpu import get_preset
    from gpu_kernel_sim.simulator import synthetic_kernels
    from gpu_kernel_sim.tiling import naive_traffic, shared_memory_per_block
    gpu, grid = get_preset("a100"), {}
    for tile in (0, 8, 16, 32, 64):
        traffic = tiled_traffic(4096, 4096, 4096, tile=tile) if tile else naive_traffic(4096, 4096, 4096)
        for stride in (1, 2, 4, 8, 16, 32):
            for regs in (16, 32, 64, 128):
                shared = shared_memory_per_block(tile) if tile else 0
                try:
                    k = simulate_kernel(KernelSpec("matmul", flops=traffic.flops, bytes_moved=traffic.global_bytes, threads_per_block=256, registers_per_thread=regs, shared_memory_per_block_bytes=shared, coalescing_efficiency=analyze_stride(stride).efficiency), gpu)
                    grid[f"{tile}|{stride}|{regs}"] = [r(k.predicted_time_ms, 1), r(k.achieved_tflops, 3), r(traffic.arithmetic_intensity, 3), k.bound.value, r(k.occupancy.occupancy, 3), k.occupancy.limiting_factor, r(k.ideal_time_s * 1000, 1)]
                except ValueError:
                    grid[f"{tile}|{stride}|{regs}"] = None
    points = []
    for k in synthetic_kernels():
        s = simulate_kernel(k, gpu)
        points.append([k.name, r(k.arithmetic_intensity, 4), r(s.achieved_tflops, 3), s.bound.value, r(s.efficiency_vs_roofline, 3)])
    b = run_benchmark()
    flat = lambda v: {k: flat(x) for k, x in v.items()} if isinstance(v, dict) else r(v, 4) if isinstance(v, float) else v if isinstance(v, (int, str)) else str(v)[:80]
    return {"peak": gpu.peak_fp32_tflops, "bandwidth": gpu.peak_memory_bandwidth_gb_s, "ridge": r(gpu.ridge_point_flops_per_byte, 2), "grid": grid, "points": points, "bench": flat(b), "stride": [[s, r(analyze_stride(s).efficiency, 3)] for s in (1, 2, 4, 8, 16, 32)], "occupancy": [[q, r(calculate_occupancy(256, q).occupancy, 3)] for q in range(8, 200, 8)]}


@records("riscv-cpu-emulator")
def riscv() -> dict:
    from riscv_cpu import CPU, assemble
    from riscv_cpu import pipeline as pipe
    from riscv_cpu.disassembler import disassemble
    from riscv_cpu.programs import PROGRAMS
    out = {}
    for name, source in PROGRAMS.items():
        cpu = CPU(); cpu.load_assembly(assemble(source)); run = cpu.run()
        item = {"instructions": run.instructions, "loads": cpu.stats.loads, "stores": cpu.stats.stores, "taken": cpu.stats.branches_taken}
        for forward in (True, False):
            shots = []

            def watch(frame, event, _):                              # read the emulator's own stages, cycle by cycle
                if frame.f_code.co_name != "simulate_pipeline":
                    return None
                if event == "line" and len(shots) < 34:
                    v = frame.f_locals
                    if "stages" in v and "cycles" in v and v["cycles"] == len(shots) and v["cycles"] >= 0 and frame.f_lineno == first:
                        shots.append({k: (s.index if s else None) for k, s in v["stages"].items()})
                return watch
            import inspect
            lines, start = inspect.getsourcelines(pipe.simulate_pipeline)
            first = start + next(i for i, ln in enumerate(lines) if ln.strip().startswith("cycles += 1"))
            sys.settrace(watch)
            rep = pipe.simulate_pipeline(cpu.trace, forwarding=forward)
            sys.settrace(None)
            item["on" if forward else "off"] = {"cycles": rep.cycles, "cpi": r(rep.cpi), "stalls": rep.data_stalls, "flushes": rep.control_flushes, "bubbles": rep.control_bubbles, "shots": [[s[k] for k in ("IF", "ID", "EX", "MEM", "WB")] for s in shots]}
        text = []
        for pc, word in cpu.trace[:26]:
            try:
                text.append(str(disassemble(word, pc) if disassemble.__code__.co_argcount > 1 else disassemble(word)))
            except Exception:
                text.append(hex(word))
        item["asm"] = text
        out[name] = item
    return out


@records("hardware-verification-testbench")
def testbench() -> dict:
    from hw_verify.campaign import run_bug_campaign, run_closure
    out = {"closure": [], "bugs": []}
    for dut in ("fifo", "alu", "cache"):
        c = run_closure(dut, seed=42, batch=20)
        h = c.history
        keep = h if len(h) < 60 else h[:: max(1, len(h) // 60)] + [h[-1]]
        out["closure"].append({"dut": dut, "closed": c.txns_to_closure, "bins": c.total_bins, "history": [[a, r(b, 1)] for a, b in keep]})
    for b in run_bug_campaign():
        out["bugs"].append({"name": b.bug.name.replace("_", " "), "dut": b.bug.dut, "what": b.bug.description, "caught": b.detected, "seeds": f"{b.seeds_detected}/{b.seeds_tried}", "median": b.median_txns_to_detect})
    return out


@records("connected-systems-telemetry-platform")
def devices() -> dict:
    from connected_systems.cli import run_demo
    from connected_systems.platform import ConnectedSystemsPlatform
    from connected_systems.rollout import make_manifest
    from connected_systems.simulator import build_fleet
    out = {"demo": run_demo(n_devices=48, rounds=12), "rollouts": {}}
    for name, fails in {"good": set(), "bad": {0, 1, 4}, "late": {14, 15, 17, 19, 21, 22, 23}}.items():
        p = ConnectedSystemsPlatform()
        ids = build_fleet(p, 48, 42)
        roll = p.rollouts.create(make_manifest("firmware", "fw-2.0.0", b"synthetic-image", p.platform_key), ids, rings=(.05, .25, .5, 1.0), error_threshold=.2)
        frames, order = [], {d: i for i, d in enumerate(ids)}
        for _ in range(4):
            if roll.state.value in ("rolled_back", "completed", "paused"):
                break
            try:
                batch = p.rollouts.advance(roll.rollout_id, 0.)
            except Exception:
                break
            for d in batch:
                if roll.state.value in ("rolled_back", "paused"):
                    break
                p.rollouts.report(roll.rollout_id, d, success=len(roll.outcomes) not in fails, ts=0.)
            frames.append({"ring": roll.ring_index, "state": roll.state.value, "failed": [order[d] for d, ok in roll.outcomes.items() if not ok], "new": [order[d] for d in ids if p.registry.require(d).firmware_version == "fw-2.0.0"], "tried": [order[d] for d in roll.targeted], "error": r(roll.error_rate if not callable(roll.error_rate) else roll.error_rate())})
        out["rollouts"][name] = frames
    return out


# ------------------------------------------------------------------ running them
def one(name: str, repos: Path) -> dict:
    repo, _ = RECORDERS[name]
    root = repos / repo
    env = dict(os.environ, REPO=str(root), PYTHONPATH=os.pathsep.join([str(root / "src"), str(root)]) if not (root / "src" / "__init__.py").exists() else str(root), PYTHONDONTWRITEBYTECODE="1")
    started = time.time()
    done = subprocess.run([sys.executable, __file__, "--inside", name], env=env, capture_output=True, text=True, cwd=tempfile.gettempdir(), timeout=1500)
    if done.returncode:
        print(f"{name}: failed\n{done.stderr[-1500:]}")
        return {}
    data = json.loads(done.stdout.splitlines()[-1])
    print(f"{name:14} {len(json.dumps(data, separators=(',', ':'))) / 1024:6.1f} KB  {time.time() - started:5.1f} s")
    return data


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--repos", type=Path, default=Path.home() / "code"); args.add_argument("--only", nargs="*"); args.add_argument("--inside", help=argparse.SUPPRESS)
    o = args.parse_args()
    if o.inside:
        noisy, sys.stdout = sys.stdout, sys.stderr
        data = RECORDERS[o.inside][1]()
        sys.stdout = noisy
        print(json.dumps(data, separators=(",", ":"), ensure_ascii=False, default=str))
        return
    kept = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name in o.only or RECORDERS:
        got = one(name, o.repos)
        if got:
            kept[RECORDERS[name][0]] = got
            OUT.write_text(json.dumps(kept, separators=(",", ":"), ensure_ascii=False, sort_keys=True))
    print(f"{len(kept)} of {len(RECORDERS)} projects, {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()

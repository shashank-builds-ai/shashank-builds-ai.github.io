"""Live benches for the lab. Each one drives a package from Shashank's GitHub.

Nothing here reimplements an algorithm. Where the page needs to show the inside
of one (the path a search took, the frames of an anneal), a small subclass
listens in and the package does the work.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable


def _ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


# --------------------------------------------------------------------------
# vector search: hnsw_vector_db
# --------------------------------------------------------------------------
_INDEX: dict = {}


def hnsw_build(n: int = 420, m: int = 5, ef_construction: int = 48, seed: int = 7) -> dict:
    from hnsw_vector_db import ExactIndex, HNSWIndex

    class Traced(HNSWIndex):
        """The package's index, noting each distance it computes while searching."""

        tracing = False

        def _dist(self, query, query_norm, node):
            d = super()._dist(query, query_norm, node)
            if self.tracing:
                self.seen.append((self.names[id(node)], d))
            return d

        def _layer(self, run, entry, layer):
            if not self.tracing:
                return run()
            self.seen = []
            out = run()
            best, hops = math.inf, []
            for name, d in self.seen:
                if d < best:
                    best = d
                    hops.append(name)
            self.trace.append({"layer": layer, "from": entry, "hops": hops, "seen": [name for name, _ in self.seen]})
            return out

        def _greedy_descend(self, query, qnorm, entry, layer):
            return self._layer(lambda: HNSWIndex._greedy_descend(self, query, qnorm, entry, layer), entry, layer)

        def _search_layer(self, query, qnorm, entry_points, ef, layer):
            return self._layer(lambda: HNSWIndex._search_layer(self, query, qnorm, entry_points, ef, layer), entry_points[0], layer)

    rng = random.Random(seed)
    centres = [(rng.uniform(.10, .90), rng.uniform(.12, .88)) for _ in range(11)]
    points = []
    while len(points) < n:
        cx, cy = rng.choice(centres)
        x, y = rng.gauss(cx, .062), rng.gauss(cy, .070)
        if .02 < x < .98 and .02 < y < .98:
            points.append((round(x, 4), round(y, 4)))
    started = time.perf_counter()
    index, exact = Traced(dim=2, metric="euclidean", m=m, ef_construction=ef_construction, ef_search=16, seed=seed), ExactIndex(2, "euclidean")
    for i, p in enumerate(points):
        index.insert(str(i), p)
        exact.insert(str(i), p)
    built = _ms(started)
    index.names = {id(node): int(name) for name, node in index._nodes.items()}
    _INDEX.update(index=index, exact=exact, n=n)
    layers = []
    for layer in range(index.max_level + 1):
        members = [int(name) for name, node in index._nodes.items() if node.level >= layer]
        edges = sorted({(min(int(a), int(b)), max(int(a), int(b))) for a, node in index._nodes.items() if node.level >= layer for b in node.neighbours[layer]})
        layers.append({"nodes": members, "edges": [list(e) for e in edges]})
    return {"points": [list(p) for p in points], "layers": layers, "ms": built, "m": m}


def hnsw_search(x: float, y: float, ef: int = 16, k: int = 6) -> dict:
    if "index" not in _INDEX:
        hnsw_build()
    index, exact = _INDEX["index"], _INDEX["exact"]
    index.trace, index.tracing = [], True
    started = time.perf_counter()
    found = index.search((x, y), k=k, ef_search=ef)
    took = _ms(started)
    index.tracing = False
    truth = [int(name) for name, _ in exact.search((x, y), k=k)]
    got = [int(name) for name, _ in found]
    for step in index.trace:
        step["from"] = int(step["from"])
    compared = len({name for step in index.trace for name in step["seen"]})
    return {"query": [x, y], "ef": ef, "k": k, "trace": index.trace, "found": got, "truth": truth,
            "recall": round(len(set(got) & set(truth)) / k, 3), "compared": compared, "of": _INDEX["n"], "ms": took}


# --------------------------------------------------------------------------
# gateway: llm_gateway
# --------------------------------------------------------------------------
LANES = (("primary", .42, 0.0030, 0.0150), ("backup", .66, 0.0025, 0.0100), ("local", 1.10, 0.0, 0.0))


class Gateway:
    """Three made-up providers behind the package's router, on a clock we control."""

    def __init__(self) -> None:
        from decimal import Decimal

        from llm_gateway.budget import BudgetLedger, token_cost
        from llm_gateway.circuit_breaker import CircuitBreaker
        from llm_gateway.config import ProviderConfig, ResilienceConfig
        from llm_gateway.errors import AllProvidersFailed, ProviderError
        from llm_gateway.health import HealthTracker
        from llm_gateway.metrics import Metrics
        from llm_gateway.models import ChatRequest, ProviderResult
        from llm_gateway.routing import ProviderBinding, Router

        self.now, self.down, self.rng = 0.0, set(), random.Random(3)
        session = self

        class Scripted:
            """Answers after a pretend delay, or fails when its lane is closed."""

            def __init__(self, name: str, latency: float) -> None:
                self.name, self.latency = name, latency

            async def complete(self, request):
                if self.name in session.down:
                    session.now += .25
                    raise ProviderError(f"{self.name} is unavailable")
                session.now += self.latency * session.rng.uniform(.8, 1.25)
                return ProviderResult(content="ok", model=self.name, prompt_tokens=420, completion_tokens=180)

        async def no_wait(seconds: float) -> None:
            session.now += seconds

        clock = lambda: session.now
        self.prices = {name: (a, b) for name, _, a, b in LANES}
        bindings = {
            name: ProviderBinding(
                ProviderConfig(name=name, kind="echo", model=name, input_usd_per_1k_tokens=a, output_usd_per_1k_tokens=b),
                Scripted(name, latency), CircuitBreaker(failure_threshold=2, reset_seconds=12.0, clock=clock))
            for name, latency, a, b in LANES
        }
        self.router = Router(bindings, {"default": [lane[0] for lane in LANES]},
                             ResilienceConfig(max_attempts_per_provider=2, backoff_seconds=.1), Metrics(),
                             sleep=no_wait, health=HealthTracker(), clock=clock)
        self.ledger, self.cost, self.zero = BudgetLedger({"demo": 1.0}), token_cost, Decimal(0)
        self.request = ChatRequest(messages=[{"role": "user", "content": "word " * 420}], max_tokens=256)
        self.failed, self.count, self.served = AllProvidersFailed, 0, 0

    async def send(self) -> dict:
        self.count += 1
        hold = self.ledger.reserve("demo", self.router.estimate_cost("default", self.request))
        before = self.now
        try:
            routed = await self.router.complete("default", self.request)
        except self.failed as exc:
            self.ledger.release(hold)
            return self.state(attempts=exc.attempts, served=None, latency=self.now - before)
        price = self.cost(routed.result.prompt_tokens, routed.result.completion_tokens, *self.prices[routed.provider_name])
        self.ledger.commit(hold, price)
        self.served += 1
        return self.state(attempts=routed.attempts, served=routed.provider_name, latency=self.now - before)

    def state(self, **extra) -> dict:
        health = self.router.provider_health()
        return {"n": self.count, "answered": self.served, "down": sorted(self.down), "breakers": self.router.breaker_states(),
                "health": {k: round(v.score, 2) for k, v in health.items()}, "spent": round(self.ledger.snapshot("demo")["spent_usd"], 4),
                "clock": round(self.now, 1), **extra}


_GATE: dict[str, Gateway] = {}


async def gateway(action: str = "send", lane: str = "", seconds: float = 0.0) -> dict:
    if action == "reset" or "now" not in _GATE:
        _GATE["now"] = Gateway()
    g = _GATE["now"]
    if action == "close":
        g.down.add(lane)
    elif action == "open":
        g.down.discard(lane)
    elif action == "wait":
        g.now += max(0.0, min(seconds, 60.0))
    elif action == "send":
        g.now += .6
        return await g.send()
    return g.state()


# --------------------------------------------------------------------------
# dispatch: field_dispatch
# --------------------------------------------------------------------------
def dispatch(seed: int = 7, jobs: int = 22, technicians: int = 5) -> dict:
    from field_dispatch import DispatchOptimizer, generate_day, nearest_technician_baseline

    day = generate_day(seed=seed, n_jobs=jobs, n_technicians=technicians)
    where = {j.job_id: j for j in day.jobs}

    def pack(plan) -> dict:
        routes = []
        for route in plan.routes:
            tech = next(t for t in day.technicians if t.tech_id == route.tech_id)
            routes.append({"tech": tech.tech_id, "home": [round(tech.home.x_km, 2), round(tech.home.y_km, 2)],
                           "stops": [{"id": s.job_id, "at": [round(where[s.job_id].location.x_km, 2), round(where[s.job_id].location.y_km, 2)],
                                      "late": round(s.late_min), "start": s.start, "skill": where[s.job_id].skill} for s in route.scheduled]})
        late = sum(s["late"] for r in routes for s in r["stops"])
        return {"routes": routes, "on_time": round(plan.sla_hit_rate * 100), "late_min": late, "travel_min": round(plan.travel_min),
                "unassigned": [{"id": u.job_id, "at": [round(where[u.job_id].location.x_km, 2), round(where[u.job_id].location.y_km, 2)],
                                "why": u.reason.value.replace("_", " ")} for u in plan.unassigned]}

    baseline = pack(nearest_technician_baseline(day.jobs, day.technicians))
    started = time.perf_counter()
    plan = DispatchOptimizer(max_local_search_rounds=14).plan(day.jobs, day.technicians)
    return {"seed": seed, "jobs": jobs, "size": 30, "before": baseline, "after": pack(plan), "ms": _ms(started)}


# --------------------------------------------------------------------------
# drift: ml_drift_monitor
# --------------------------------------------------------------------------


def _sample(seed: int, n: int, shift: float, spread: float) -> list[float]:
    rng = random.Random(seed)
    return [rng.gauss(0, 1) * spread + shift for _ in range(n)]


def drift(shift: float = 0.0, spread: float = 1.0, n: int = 900) -> dict:
    from ml_drift_monitor.monitor import Thresholds
    from ml_drift_monitor.stats import bin_edges, bin_proportions, ks_statistic, population_stability_index

    started = time.perf_counter()
    reference, current = _sample(11, n, 0, 1), _sample(12, n, shift, spread)
    psi, ks = population_stability_index(reference, current), ks_statistic(reference, current)
    took = _ms(started)
    edges = [-4 + i * .25 for i in range(33)]

    def histogram(values: list[float]) -> list[float]:
        counts = [0] * 32
        for v in values:
            counts[min(31, max(0, int((v + 4) / .25)))] += 1
        return [round(c / len(values), 4) for c in counts]

    limits = Thresholds()
    quantiles = bin_edges(reference)
    return {"shift": shift, "spread": spread, "psi": round(psi, 4), "ks": round(ks, 4), "ms": took,
            "edges": edges, "reference": histogram(reference), "current": histogram(current),
            "bins": [round(q, 3) for q in quantiles], "share": [round(p, 3) for p in bin_proportions(current, quantiles)],
            "limits": {k: v for k, v in vars(limits).items() if isinstance(v, (int, float))}}


# --------------------------------------------------------------------------
# floorplan: chip_floorplan
# --------------------------------------------------------------------------
def floorplan(blocks: int = 34, seed: int = 4, iterations: int = 15000, frames: int = 70) -> dict:
    from chip_floorplan import AnnealConfig, SimulatedAnnealingPlacer, generate_clustered_netlist

    netlist = generate_clustered_netlist(num_blocks=blocks, num_nets=blocks * 3, seed=seed)
    every, shots = max(1, iterations // frames), []

    class Filmed(SimulatedAnnealingPlacer):
        """The package's annealer, with a camera: copies positions every so often."""

        count = 0

        def _propose(self, nets, evaluator, movable, rng, radius):
            if self.count % every == 0:
                x, y, turned = evaluator.snapshot()
                shots.append([[round(a, 1), round(b, 1), int(c)] for a, b, c in zip(x, y, turned)] + [round(evaluator.hpwl)])
            self.count += 1
            return super()._propose(nets, evaluator, movable, rng, radius)

    started = time.perf_counter()
    result = Filmed(AnnealConfig(seed=seed, iterations=iterations)).place(netlist, initial="random")
    final = [[round(v, 1) for v in result.placement.position(b.block_id)] + [int(result.placement.is_rotated(b.block_id))] for b in netlist.blocks]
    shots.append(final + [round(result.metrics.hpwl)])
    index = {b.block_id: i for i, b in enumerate(netlist.blocks)}
    return {"outline": [netlist.outline.width, netlist.outline.height],
            "blocks": [[round(b.width, 2), round(b.height, 2)] for b in netlist.blocks],
            "nets": [sorted({index[p.block_id] for p in net.pins}) for net in netlist.nets],
            "frames": [{"at": s[:-1], "wire": s[-1]} for s in shots],
            "from": shots[0][-1], "to": round(result.metrics.hpwl), "legal": result.metrics.is_legal,
            "iterations": iterations, "ms": _ms(started)}


# --------------------------------------------------------------------------
# one door for the page
# --------------------------------------------------------------------------
BENCHES: dict[str, Callable] = {
    "hnsw_build": hnsw_build, "hnsw_search": hnsw_search, "gateway": gateway,
    "dispatch": dispatch, "drift": drift, "floorplan": floorplan,
}

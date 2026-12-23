"""The facts. Everything the site says about Shashank starts here.

Rules this file follows:
  * career facts come from the resume, word for word where they carry a number,
    and in the resume's order: Walmart, then Google, then Microsoft
  * project numbers come from each repository, with the test counts from a run
    of every suite on the build date
  * anything measured on generated data says so
"""

from __future__ import annotations

from dataclasses import dataclass, field

NAME = "Shashank Narayandas"
ROLE = "AI/ML engineer"
PLACE = "New York, NY"
BIO = ("I'm an AI/ML engineer in New York, with five years at Walmart, Google and Microsoft. I built the event streaming behind "
       "Walmart's store orders in two countries, and raised Google Maps' lane-change recall by 20%.")
EMAIL = "shashank.n.aiml@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/shashank-ai-ml/"
GITHUB = "https://github.com/shashank-builds-ai"
TESTED_ON = "22 December 2026"


@dataclass(frozen=True)
class Work:
    """One line of the resume: what changed, how, and the demo that shows it."""

    title: str
    how: str
    demo: str = ""


@dataclass(frozen=True)
class Job:
    id: str
    scene: str               # the 3D scene behind its title
    company: str
    title: str
    dates: str
    where: str
    headline: str
    summary: str
    figures: tuple[tuple[str, str], ...]
    work: tuple[Work, ...]   # every bullet of the resume, in the resume's order
    repos: tuple[str, ...] = ()


# in the order of the resume: the current job first
JOBS: dict[str, Job] = {
    j.id: j
    for j in [
        Job(
            id="walmart", scene="store", company="Walmart Global Tech", title="Data & ML Engineer",
            dates="May 2025 – present", where="Bentonville, AR (remote)",
            headline="The data services behind store orders and floor plans.",
            summary="I build the platforms behind Walmart's Store Feature Order Tool and Feature Space Planning, for stores in the US and Canada.",
            figures=(("2", "markets on one streaming pipeline"), ("7", "services through one schema change"), ("34", "security vulnerabilities cleared")),
            work=(
                Work("One pipeline, two countries",
                     "I built a multi-tenant Pub/Sub pipeline in Python. A request filter tags each event with its market, every market gets its own producer "
                     "and topic at startup, and a new market needs only configuration. More than 45 unit tests cover 100% of it.", "streams"),
                Work("No load runs twice",
                     "An idempotent trigger with an atomic single-run guard ended duplicate loads and double-counted records. Overlapping requests get a "
                     "409 Conflict, and every job run tracks its status and lineage.", "guard"),
                Work("One schema change, seven services, nothing broken",
                     "I sequenced versioned Liquibase migrations with rollback, then released the shared models, the clients and the services. "
                     "The database assigns the next sequence number and rejects duplicates.", "rollout"),
                Work("Planning data that comes out the same every time",
                     "Deterministic ordering and soft-delete history made planning datasets reproducible. Validated schemas, shared entities and typed "
                     "clients moved into shared libraries, which removed schema drift."),
                Work("34 vulnerabilities cleared, two releases shipped",
                     "I rebuilt CI/CD with SonarQube and Snyk gates, hardened Kubernetes deployments and secrets, and tuned production connection pools "
                     "under change control."),
            ),
            repos=("event-driven-streaming-data-platform", "containerized-data-services-cicd"),
        ),
        Job(
            id="google", scene="road", company="Google", title="Machine Learning Engineer",
            dates="May 2024 – Apr 2025", where="Remote",
            headline="When a lane moves, the map should know.",
            summary="I worked on the global Google Maps pipeline that finds changed road lanes from GNSS traces, the location trails vehicles leave behind.",
            figures=(("+20%", "lane-churn recall, worldwide"), ("+14%", "accuracy")),
            work=(
                Work("More lanes caught, fewer mistakes",
                     "I led the integration of two new trace sources, aGMM and iGMM, into the detection pipeline. Global recall rose by 20% and accuracy by 14%.", "lane"),
                Work("LLM-based detection inside the pipeline",
                     "I designed and implemented LLM-based detection algorithms that improved lane-level churn detection."),
                Work("Every trace on its own",
                     "I led a redesign of trace snapping and filtering into a flattened Flume architecture. It processes each trace individually instead of "
                     "loading in-memory collections.", "flume"),
                Work("Traces put back where they belong",
                     "I computed GNSS-to-map offsets that correct positional error before traces are snapped to lanes."),
            ),
            repos=("google-maps-lane-churn-detection", "llm-based-detection-maps-data"),
        ),
        Job(
            id="microsoft", scene="hall", company="Microsoft", title="Data Engineer",
            dates="Aug 2020 – Jan 2023", where="Hyderabad, India",
            headline="Find the change that broke the cluster.",
            summary="I analysed telemetry, investigated incidents and reported on service levels for production clusters.",
            figures=(),
            work=(
                Work("Incidents closed end to end",
                     "I ran root-cause analysis in Azure Data Explorer with KQL, validated it in SQL Server, and lined alerts up with deployments, "
                     "configuration changes and task runs. Only unresolved issues went further, with their full technical and business impact.", "timeline"),
                Work("Service levels anyone could see",
                     "I tracked time to acknowledge, time to mitigate and incident ageing against service targets, and maintained the Power BI dashboards "
                     "management used to follow them."),
                Work("A team with the answers written down",
                     "I wrote the SOPs and troubleshooting guides, mentored engineers, and kept Azure DevOps work items accurate on severity, priority and ownership."),
            ),
            repos=("azure-data-explorer-sla-reporting",),
        ),
    ]
}

EDUCATION = ("Master of Science, Data Science", "Webster University", "December 2024")
CERTS = (
    ("Claude Certified Architect – Foundations", "Anthropic"),
    ("Microsoft Power BI", ""),
    ("Advanced Data Analysis", ""),
    ("Cloud Computing Fundamentals", ""),
)


@dataclass(frozen=True)
class Project:
    repo: str
    name: str
    group: str
    does: str
    result: str                 # the measured headline
    tests: int
    basis: str = "synthetic"    # synthetic | measured | recorded
    bench: str = ""             # id of the live bench, when there is one
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def problem(self) -> str:
        """The sentence a customer would say, before anyone mentions software."""
        return PROBLEMS[self.repo]

    @property
    def url(self) -> str:
        return f"{GITHUB}/{self.repo}"


PROBLEMS = {
    "agent-orchestration-system": "The agent acted before anyone approved it",
    "rag-hybrid-search-pipeline": "Nobody trusts the chatbot's answers",
    "llm-gateway-fallback-routing": "When the model provider goes down, so do we",
    "hnsw-vector-database": "Search is too slow at this size",
    "mcp-server-toolkit": "Every tool needs its own integration",
    "lora-finetuning-from-scratch": "Fine-tuning the whole model costs too much",
    "llm-eval-harness": "The new prompt broke something, and we found out late",
    "ml-drift-detection-monitor": "The model was fine in March",
    "semantic-cache-llm": "We pay for the same answer again and again",
    "field-service-dispatch-optimizer": "Technicians keep arriving late",
    "support-ticket-triage-copilot": "Support can't keep up with the queue",
    "revenue-leakage-detection-engine": "Somewhere, we bill less than we should",
    "supply-chain-delay-risk-engine": "Suppliers slip and we hear about it last",
    "customer-churn-save-playbook-engine": "Customers leave before we notice",
    "enterprise-data-migration-validator": "We cut over on Friday. Are we ready?",
    "google-maps-lane-churn-detection": "The road changed and the map didn't",
    "llm-based-detection-maps-data": "Bad map records hide among good ones",
    "event-driven-streaming-data-platform": "The same event was counted twice",
    "azure-data-explorer-sla-reporting": "What changed just before it broke?",
    "containerized-data-services-cicd": "A new schema broke the old clients",
    "chip-floorplan-placer": "The wires on this chip are too long",
    "gpu-fleet-telemetry-monitor": "GPUs fail in the middle of a run",
    "gpu-kernel-performance-simulator": "Will this kernel be fast? We don't own the GPU yet",
    "riscv-cpu-emulator": "Where do the cycles go?",
    "hardware-verification-testbench": "The bug only shows up after the chip is made",
    "connected-systems-telemetry-platform": "A bad firmware update reached every device",
}

GROUPS = (
    ("agents", "Agents and LLM systems"),
    ("business", "Forward deployed systems"),
    ("rebuilds", "Rebuilt from my day jobs"),
    ("hardware", "Hardware and fleets"),
)

PROJECTS: tuple[Project, ...] = (
    # ---- agents and LLM systems
    Project("agent-orchestration-system", "Agent orchestration", "agents",
            "A supervisor plans, specialist agents call allow-listed tools, and any write waits for a person.",
            "Runs pause for approval and resume from SQLite after a restart", 68, "measured", "agent",
            ("Every state change lands in an append-only audit trail before the next step starts.",
             "Tool arguments are checked against a schema, and permission errors are never retried.")),
    Project("rag-hybrid-search-pipeline", "Hybrid-search RAG", "agents",
            "Keyword and vector search run side by side, merge by rank, and every quote is checked before it ships.",
            "An answer whose citations fail verification is refused", 56, "measured", "rag",
            ("BM25, reciprocal-rank fusion and the reranker are written from scratch.",
             "Runs end to end with no API key and no model download.")),
    Project("llm-gateway-fallback-routing", "LLM gateway", "agents",
            "One endpoint for every model provider, with budgets, rate limits and automatic failover.",
            "A team is charged once per answer, however many providers were tried", 43, "measured", "gateway",
            ("Three-state circuit breaker per provider, plus graded health scores.",
             "Budgets are reserved first, then settled at the real token cost.")),
    Project("hnsw-vector-database", "Vector database", "agents",
            "Approximate nearest-neighbour search on a layered graph, built in pure Python.",
            "Recall 0.955 at 10,000 vectors, 28 times faster than exact search", 61, "synthetic", "hnsw",
            ("Metadata filters fall back to an exact scan when they are very selective.",
             "Soft deletes keep the graph connected until compaction.")),
    Project("mcp-server-toolkit", "MCP server toolkit", "agents",
            "A Model Context Protocol server and client built from the JSON-RPC layer up.",
            "One core, three transports: in-process, stdio and HTTP", 57, "measured", "",
            ("Tool inputs are validated against JSON Schema before a handler runs.",
             "In-flight requests can be cancelled cooperatively.")),
    Project("lora-finetuning-from-scratch", "LoRA from scratch", "agents",
            "A small transformer with hand-written backpropagation, fine-tuned through low-rank adapters.",
            "Style loss 2.47 to 1.77 while training 8.71% of the parameters", 48, "measured", "",
            ("Every gradient is checked against finite differences.",
             "Merging the adapters back reproduces the same loss exactly.")),
    Project("llm-eval-harness", "LLM eval harness", "agents",
            "Scores model answers against a dataset and names every case that got worse between two runs.",
            "A regression fails the CI job", 73, "measured", "",
            ("Exact, contains, regex, JSON schema, latency and cost scorers.",
             "Bootstrap confidence intervals for candidate against baseline.")),
    Project("ml-drift-detection-monitor", "Drift monitor", "agents",
            "Compares live data with training data and says which feature moved.",
            "PSI, KS and Jensen-Shannon written from scratch", 50, "measured", "drift",
            ("Also catches schema changes and missing values.",
             "Standard library only.")),
    Project("semantic-cache-llm", "Semantic cache", "agents",
            "Answers a repeated question from memory, even when it is worded differently.",
            "Similarity threshold, expiry and eviction, with savings tracked", 41, "measured", "",
            ("Entries are isolated by namespace.",)),
    # ---- forward deployed
    Project("field-service-dispatch-optimizer", "Field dispatch optimizer", "business",
            "Sends the right technician, with the right part, inside the customer's window.",
            "On-time jobs 74.6%, against 57.6% for nearest-technician dispatch", 60, "synthetic", "dispatch",
            ("Skills, certificates, van stock and shift limits are never violated.",
             "Every unassigned job comes with a reason a dispatcher can act on.")),
    Project("support-ticket-triage-copilot", "Support ticket triage", "business",
            "Sorts, scores and routes support tickets, and asks a person before anything risky goes out.",
            "Category accuracy 0.943 on 400 tickets", 68, "synthetic", "",
            ("Finds duplicates and predicts SLA breaches.",
             "Every decision is explained term by term.")),
    Project("revenue-leakage-detection-engine", "Revenue leakage detection", "business",
            "Recomputes what each customer should have been billed and finds the difference.",
            "Recovered 99.98% of leaked dollars, with no miss across 300 accounts", 49, "synthetic", "",
            ("Six kinds of leakage, each with line-level evidence.",
             "Exact decimal money throughout.")),
    Project("supply-chain-delay-risk-engine", "Supply chain delay risk", "business",
            "Predicts late shipments and pays to expedite only when it is worth it.",
            "+$7.6M net on 5,000 shipments, against −$33.6M for expediting everything", 88, "synthetic", "",
            ("Joins delay probability, days of cover and expedite cost.",)),
    Project("customer-churn-save-playbook-engine", "Customer churn playbook", "business",
            "Picks which accounts to save, and how, inside a fixed budget of hours and discounts.",
            "Churn AUC 0.830 on 3,000 accounts", 79, "synthetic", "",
            ("Beats highest-revenue-first by about 28% on expected retained revenue.",)),
    Project("enterprise-data-migration-validator", "Data migration validator", "business",
            "Answers one question with evidence: are we ready to cut over on Friday?",
            "Defect F1 0.987 on 343 injected defects", 82, "synthetic", "",
            ("Produces an ordered repair plan and a rollback plan.",)),
    # ---- rebuilt from day jobs
    Project("google-maps-lane-churn-detection", "Lane-churn detection", "rebuilds",
            "GNSS traces in, per-trace features, and a verdict on whether the lane moved.",
            "Recall 0.92 and accuracy 0.96", 14, "synthetic", "",
            ("A clean rebuild of the approach, with no Google code or data.",
             "Its features and training code power the lane demo on this page.")),
    Project("llm-based-detection-maps-data", "LLM detection for map data", "rebuilds",
            "Asks a model to judge each road record, then checks its verdicts against known faults.",
            "Five anomaly types, with malformed answers counted as errors", 37, "synthetic", "",
            ("Runs offline by default, or against any OpenAI-compatible API.",)),
    Project("event-driven-streaming-data-platform", "Event streaming platform", "rebuilds",
            "Per-market topics, versioned contracts and loads that cannot run twice.",
            "The same event delivered twice is loaded once", 29, "synthetic", "",
            ("A second concurrent run of the same job is refused.",
             "Every loaded event records which run loaded it.")),
    Project("azure-data-explorer-sla-reporting", "Incident and SLA analytics", "rebuilds",
            "Lines incidents up against the change that came just before them.",
            "Same-cluster changes within 60 minutes, in Python and in KQL", 21, "synthetic", "",
            ("Its telemetry generator feeds the incident timeline on this page.",)),
    Project("containerized-data-services-cicd", "Containerized data service", "rebuilds",
            "A FastAPI service with versioned contracts, Kubernetes manifests and a CI pipeline.",
            "Old and new schema versions accepted side by side", 18, "measured", "",
            ("Unknown schema versions are rejected, never silently ingested.",)),
    # ---- hardware and fleets
    Project("chip-floorplan-placer", "Chip floorplan placer", "hardware",
            "Arranges chip blocks by simulated annealing until the wiring is short and nothing overlaps.",
            "65.2% less wire than random placement at 120 blocks", 44, "synthetic", "placer",
            ("Re-scores only what a move touches, about 17,000 moves a second.",)),
    Project("gpu-fleet-telemetry-monitor", "GPU fleet monitor", "hardware",
            "Watches 64 GPUs and says which one to drain before it fails.",
            "15 of 15 planted faults caught, 22.8 minutes early on average", 57, "synthetic", "",
            ("No false alarm in 294 healthy GPU-hours.",)),
    Project("gpu-kernel-performance-simulator", "GPU kernel simulator", "hardware",
            "Predicts how a CUDA kernel will perform without owning the GPU.",
            "98.2% of 400 kernels classified correctly", 59, "synthetic", "",
            ("Occupancy, coalescing, tiling, divergence and the roofline model.",)),
    Project("riscv-cpu-emulator", "RISC-V emulator", "hardware",
            "Runs real RV32I programs and counts every stall in a five-stage pipeline.",
            "Forwarding saves 23% to 29% of cycles on three real programs", 54, "measured", "",
            ("Includes a two-pass assembler and a disassembler.",)),
    Project("hardware-verification-testbench", "Verification testbench", "hardware",
            "Throws random traffic at three simulated chips until every case is covered.",
            "12 of 12 injected bugs caught", 59, "measured", "",
            ("No false alarm in 300,000 clean transactions.",)),
    Project("connected-systems-telemetry-platform", "Connected device platform", "hardware",
            "Signed telemetry in, faults out, and firmware rollouts that undo themselves.",
            "A failing canary rolls the fleet back automatically", 67, "synthetic", "",
            ("Forged and malformed messages go to a dead-letter queue with a reason.",)),
)

SKILLS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("AI and machine learning", ("Large language models", "Claude", "Agents", "RAG", "NLP", "Feature engineering",
                                 "Predictive analytics", "Time series", "GNSS and geospatial data")),
    ("Data engineering", ("Data pipelines", "Streaming", "GCP Pub/Sub", "Flume", "ETL/ELT", "Data modeling",
                          "Schema evolution", "Data contracts", "Orchestration")),
    ("Languages", ("Python", "SQL", "Java", "KQL", "R")),
    ("Cloud, databases and tools", ("GCP", "AWS", "Azure", "Kubernetes", "Docker", "CI/CD", "FastAPI", "Django",
                                    "PostgreSQL", "SQL Server", "MongoDB", "Redis", "Power BI")),
)


def total_tests() -> int:
    return sum(p.tests for p in PROJECTS)


def project(repo: str) -> Project:
    return next(p for p in PROJECTS if p.repo == repo)

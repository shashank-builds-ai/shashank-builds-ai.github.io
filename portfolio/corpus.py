"""The record the agent is allowed to quote from.

Two kinds of document: `work` restates the resume one achievement per heading,
in the resume's order, the current job first,
and `project` describes one repository each. The agent can only answer with
sentences that appear here, and every quote is verified before it is shown.

Sentences avoid full stops inside numbers and abbreviations, because the
retrieval package splits sentences on them.
"""

from __future__ import annotations

from .answers import answers
from .content import NEWER, PROJECTS, Newer

WORK: list[dict] = [
    {"source": "profile", "title": "Profile", "href": "#top", "kind": "work", "text": """
# Shashank Narayandas
## Who I am
I'm an AI/ML and data engineer based in New York, NY. I have 5 years of experience building production data and machine learning systems at Walmart, Google and Microsoft. I'm open to AI/ML engineer and forward deployed engineer roles.
## Languages
I work in Python, SQL, Java, KQL and R. Python is the language I use most, and all of my open-source systems are written in it.
## Machine learning and AI skills
My machine learning skills cover large language models (LLMs), Claude, natural language processing (NLP), feature engineering, predictive analytics, time series and statistical analysis, and geospatial and GNSS data.
## Data engineering skills
My data engineering skills cover data pipelines, stream and batch processing, ETL and ELT, GCP Pub/Sub, Flume, data modeling, schema evolution with Liquibase, data contracts, data quality and orchestration.
## Cloud and infrastructure skills
I've worked with GCP, with AWS (S3, RDS, Lambda, SQS) and with Azure (Azure Data Explorer and Azure DevOps). I use Kubernetes, Docker, CI/CD, Jenkins and Git.
## Databases and tools
I've used SQL Server, PostgreSQL, MySQL, MongoDB and Redis, along with FastAPI, Django and Power BI.
"""},
    {"source": "walmart", "title": "Walmart Global Tech, Data & ML Engineer", "href": "#walmart", "kind": "work", "text": """
# Walmart Global Tech, Data and ML Engineer, May 2025 to present
## The project
At Walmart, I build the data services behind the Store Feature Order Tool and Feature Space Planning, which serve store orders, fixtures, audit events and store-layout plans for US and Canada stores. This is my current job, and I work remotely.
## Event streaming
At Walmart, I launched market-partitioned event streaming for 2 markets with configuration-only onboarding by building a multi-tenant GCP Pub/Sub pipeline in Python. Each event is tagged with its market by a request filter and published asynchronously to a per-market topic.
## Test coverage
At Walmart, I shipped the streaming pipeline with 100% test coverage and more than 45 unit tests.
## Load orchestration
At Walmart, I eliminated duplicate data loads and double-counted records by building an idempotent load-orchestration service with an atomic single-run guard, per-market dispatch, and job-run status and lineage tracking. Overlapping requests get a 409 Conflict response from the API.
## Schema change across microservices
At Walmart, I shipped a schema change across 7 microservices without breaking existing consumers by sequencing versioned Liquibase migrations with rollback, then shared-model, client and service releases.
## Data contracts and quality
At Walmart, I made planning datasets reproducible and removed schema drift with deterministic ordering, soft-delete history and data contracts consolidated into shared libraries, which raised data quality for international markets.
## Security and CI/CD
At Walmart, I cleared 34 security vulnerabilities and delivered 2 production releases by rebuilding CI/CD with SonarQube and Snyk gates, hardening Kubernetes deployments and secrets, and tuning production database connection pools under change control.
"""},
    {"source": "google", "title": "Google, Machine Learning Engineer", "href": "#google", "kind": "work", "text": """
# Google, Machine Learning Engineer, May 2024 to April 2025
## The project
At Google, I worked remotely on lane-level churn detection for Google Maps, a global machine learning pipeline that finds changes in road lanes from GNSS location traces. It snaps traces to the road network, filters noise and flags lane-level change.
## Recall and accuracy
At Google, I increased global lane-churn detection recall by 20% and accuracy by 14% by leading the integration of two new trace sources, aGMM and iGMM, into the detection pipeline.
## LLM-based detection
At Google, I designed and implemented LLM-based detection algorithms within the lane-churn pipeline, using large language models to improve lane-level detection in production.
## Streaming redesign
At Google, I led a redesign of trace snapping and filtering into a flattened Flume streaming architecture that processes each trace individually instead of loading in-memory collections.
## Location accuracy
At Google, I increased road-location accuracy for lane-level mapping by computing GNSS-to-map offsets that correct positional error before geospatial traces are snapped to lanes.
"""},
    {"source": "microsoft", "title": "Microsoft, Data Engineer", "href": "#microsoft", "kind": "work", "text": """
# Microsoft, Data Engineer, August 2020 to January 2023
## The project
At Microsoft, I worked in Hyderabad, India on cluster operations data and SLA analytics, covering telemetry analysis, incident investigation and SLA reporting for production clusters.
## Incident response and root cause
At Microsoft, I resolved cluster incidents end to end by running root-cause analysis in Azure Data Explorer with KQL and validating in SQL Server, correlating alerts with deployment, configuration and task-execution events. I escalated only unresolved incidents, with full technical and business impact for stakeholders.
## SLA reporting
At Microsoft, I gave management a continuous view of SLA compliance by tracking time to acknowledge, time to mitigate and incident ageing, and by maintaining the Power BI dashboards that report cluster SLA performance.
## Documentation and mentoring
At Microsoft, I improved incident resolution across the team by authoring SOPs and troubleshooting guides, mentoring engineers and keeping Azure DevOps work items accurate on severity, priority and ownership.
"""},
    {"source": "education", "title": "Education and certificates", "href": "#about", "kind": "credential", "text": """
# Education and certificates
## Degree
I have a Master of Science in Data Science from Webster University, completed in December 2024.
## Certificates
I'm a Claude Certified Architect at the Foundations level, certified by Anthropic. I also have certificates in Microsoft Power BI, Advanced Data Analysis and Cloud Computing Fundamentals.
"""},
]

# what each repository can be quoted on: plain sentences, true to its README
DETAIL: dict[str, str] = {
    "agent-orchestration-system": "Agent Orchestration System is a multi-agent orchestrator in pure Python where a supervisor plans and specialist agents call tools. Tool calling is schema-validated and allow-listed, with timeouts and retries. Any risky step waits for human approval, and the run resumes from SQLite after a restart. Every transition lands in an append-only audit trail. Adapters for OpenAI and Anthropic models are included.",
    "rag-hybrid-search-pipeline": "RAG Pipeline with Hybrid Search is a retrieval-augmented generation (RAG) pipeline that combines BM25 keyword search with vector embeddings and reciprocal-rank fusion. Every citation is verified verbatim against its source, and unsupported questions are refused instead of hallucinated. The pipeline ships with a retrieval evaluation set, a REST API built on FastAPI and a Docker image.",
    "llm-gateway-fallback-routing": "LLM Gateway is a FastAPI service that routes LLM requests across providers such as OpenAI, Anthropic and Ollama, with automatic fallback when one fails. The gateway has circuit breakers, per-team budgets, token-bucket rate limits and Prometheus metrics with a Grafana dashboard for observability.",
    "hnsw-vector-database": "HNSW Vector Database is a vector database written from scratch in pure Python, with approximate nearest-neighbour search over embeddings. In its benchmark it kept about 95% recall at 10,000 vectors while searching about 54 times faster than exact search. The database supports metadata filters, soft deletes, persistence and a FastAPI service.",
    "mcp-server-toolkit": "MCP Server Toolkit is a Model Context Protocol (MCP) server and client built from scratch on JSON-RPC. The server offers tools, resources and prompts over stdio and HTTP, and validates every tool call against JSON Schema.",
    "lora-finetuning-from-scratch": "LoRA Fine-Tuning from Scratch trains a small transformer in NumPy with hand-written backpropagation, then fine-tunes it with LoRA adapters. The LoRA project covers deep learning fundamentals such as attention, automatic differentiation, learning-rate schedules and gradient clipping without PyTorch.",
    "llm-eval-harness": "LLM Eval Harness runs LLM evaluations against a dataset, compares two model runs and names every regression. The harness has pluggable scorers, bootstrap confidence intervals, HTML reports and exit codes that fail a CI job.",
    "ml-drift-detection-monitor": "ML Drift Detection Monitor compares live data with training data to catch model drift, schema changes and missing values. The drift monitor implements PSI, Kolmogorov-Smirnov and Jensen-Shannon statistics from scratch, and gives MLOps teams a report per feature.",
    "semantic-cache-llm": "Semantic Cache for LLMs answers repeated questions from an embedding cache to cut LLM cost and latency. The cache has similarity thresholds, expiry, eviction and namespace isolation, and runs as a FastAPI service.",
    "field-service-dispatch-optimizer": "Field Service Dispatch Optimizer assigns technicians to jobs under skill, certificate, parts and time-window constraints. On simulated days it lifted on-time jobs to about 75%, against about 58% for nearest-technician dispatch. The dispatch optimizer is an optimization system built the way a forward deployed engineer would build it on site with a customer.",
    "support-ticket-triage-copilot": "Support Ticket Triage Copilot classifies enterprise support tickets, predicts SLA breaches, finds duplicates and routes work. Customer-facing actions that carry risk wait for human approval, and every decision is explainable.",
    "revenue-leakage-detection-engine": "Revenue Leakage Detection Engine reconciles contracts, metered usage and invoices for SaaS customers. On 300 simulated accounts it found every planted leak and ranked recoveries with line-level evidence for finance teams.",
    "supply-chain-delay-risk-engine": "Supply Chain Delay Risk Engine predicts late shipments, prices stockout risk and chooses which shipments are worth expediting under a budget. The engine joins forecasting of delays with inventory cover and expedite cost.",
    "customer-churn-save-playbook-engine": "Customer Churn Save Playbook Engine scores churn risk for B2B SaaS accounts and picks save plays under limited hours and discount budget. Risk drivers are explained in plain language for customer success teams.",
    "enterprise-data-migration-validator": "Enterprise Data Migration Validator checks a customer data extract before cutover, covering schema mapping, type coercion, referential integrity and duplicate detection. The validator scores readiness and writes an ordered repair plan and a rollback plan for customer onboarding.",
    "google-maps-lane-churn-detection": "Google Maps Lane-Churn Detection is an open rebuild of the lane-churn approach on synthetic GNSS traces, using scikit-learn, pandas and NumPy. The lane-churn rebuild trains gradient boosting and logistic regression models on per-trace features.",
    "llm-based-detection-maps-data": "LLM-Based Detection for Maps Data prompts an LLM to judge road records and validates its structured JSON output. Prompt engineering, output parsing and evaluation of precision and recall are all covered by tests.",
    "event-driven-streaming-data-platform": "Event-Driven Streaming Data Platform is a Python streaming system with per-market topics, versioned data contracts, async publishing and idempotent loads. The platform exposes a FastAPI service and can publish to Google Cloud Pub/Sub.",
    "azure-data-explorer-sla-reporting": "Azure Data Explorer SLA Reporting analyses incident telemetry with pandas and KQL, and links each incident to the change that came before it. The toolkit produces SLA compliance and ageing reports.",
    "containerized-data-services-cicd": "Containerized Data Services is a FastAPI data service packaged with Docker, deployed with Kubernetes manifests and tested through a GitHub Actions CI/CD pipeline. The service enforces versioned data contracts and exposes health checks and metrics.",
    "chip-floorplan-placer": "Chip Floorplan Placer arranges chip blocks with simulated annealing, an optimization method, to shorten wiring with no overlap. The placer cut wire length by about 65% against random placement on a 120-block design.",
    "gpu-fleet-telemetry-monitor": "GPU Fleet Telemetry Monitor watches a simulated fleet of 64 GPUs and predicts failures from temperature, memory errors and utilization. The GPU monitor performs anomaly detection on streaming time series, and caught all 15 planted faults an average of 23 minutes early.",
    "gpu-kernel-performance-simulator": "GPU Kernel Performance Simulator models CUDA kernel performance without a GPU, covering occupancy, memory coalescing, tiling and the roofline model.",
    "riscv-cpu-emulator": "RISC-V CPU Emulator runs real RV32I programs in pure Python and models a five-stage pipeline with hazards and forwarding.",
    "hardware-verification-testbench": "Hardware Verification Testbench applies constrained-random testing to three simulated chip designs, and caught all 12 injected bugs.",
    "connected-systems-telemetry-platform": "Connected Systems Telemetry Platform ingests signed IoT telemetry from a simulated device fleet, detects faults and rolls firmware out in stages. A failing health gate rolls the change back automatically.",
    # ---- newer, without a dashboard yet
    "claims-anomaly-detection": "Claims Anomaly Detection finds fraud, waste and abuse in synthetic healthcare claims, covering upcoding, duplicates, impossible days and unbundling. It compares each provider with its peers and ranks what an investigator should look at first.",
    "prior-authorization-llm-pipeline": "Prior-Authorization LLM Pipeline helps a human reviewer in healthcare by retrieving policy sections and building a checklist of evidence with citations. There is no automated denial, by design.",
    "sepsis-early-warning-engine": "Sepsis Early-Warning Engine watches streaming vital signs and lab results, combines three clinical scores and raises alerts in stages, holding back repeats to avoid alarm fatigue. It is tested on synthetic patients whose onset time is known.",
    "readmission-risk-predictor": "Readmission Risk Predictor estimates the risk of a hospital readmission within 30 days, with logistic regression and gradient-boosted stumps written from scratch. The healthcare model is checked for calibration and fairness, and shows what drives each patient's score.",
    "clinical-nlp-deidentification": "Clinical NLP De-identification removes personal details from clinical notes under the HIPAA Safe Harbor categories, with natural language processing written from scratch. It also pulls out clinical facts, and knows when a note says a patient does not have something.",
    "fhir-data-quality-pipeline": "FHIR Data Quality Pipeline validates FHIR R4 healthcare records, runs data quality checks across them and builds cohorts that are ready for analysis.",
    "identity-risk-mfa-engine": "Identity Risk and MFA Engine scores every login on six signals and asks for a second factor when the risk is high. Sessions rotate, and a stolen token is caught when it is used twice.",
    "iam-policy-engine": "IAM Policy Engine decides who may do what under identity and access management policies, with explicit deny, conditions, permission boundaries and role chains, and it explains every decision.",
    "double-entry-ledger-core": "Double-Entry Ledger Core is a banking ledger with balanced journals, idempotent transfers, holds, reversals and reconciliation.",
    "banking-transaction-fraud-engine": "Banking Transaction Fraud Engine performs fraud detection on banking transactions in real time, with streaming features, a rule engine and a logistic regression model. It logs the reasons for every decision.",
}


def documents(newer: tuple[Newer, ...] = NEWER) -> list[dict]:
    """Every quotable document, ready for the retrieval package."""
    docs = [{**d, "text": d["text"].strip() + "\n"} for d in WORK]
    for p in PROJECTS:
        docs.append({
            "source": p.repo, "title": p.name, "href": p.url, "kind": "project",
            "text": f"# {p.name}\n{DETAIL[p.repo]}\n",
        })
    for p in newer:                                             # a project nobody has written up yet speaks for itself
        docs.append({"source": p.repo, "title": p.name, "href": p.url, "kind": "project", "text": f"# {p.name}\n{DETAIL.get(p.repo) or f'{p.name}: {p.does}'}\n"})
    return docs + answers(newer)

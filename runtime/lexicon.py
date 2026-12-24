"""What job posts ask for, and how to recognise it.

Each entry has a label, a pattern that spots the requirement in a job post, and
optionally a different pattern that counts as proof in the record. When there is
no proof, `closest` names the nearest thing that does have proof, so the agent
can say "no, but" instead of just "no".
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    label: str
    asks: str                 # pattern in a job post
    proof: str = ""           # pattern in the record; same as asks when empty
    closest: str = ""         # label of the nearest skill that has proof
    group: str = "tech"
    prefer: str = ""          # the repository that shows this best

    def asked_in(self, text: str) -> bool:
        return re.search(self.asks, text, re.I) is not None

    @property
    def proof_re(self) -> re.Pattern[str]:
        return re.compile(self.proof or self.asks, re.I)


def _w(*words: str) -> str:
    return r"(?<![a-z0-9+#])(?:" + "|".join(words) + r")(?![a-z0-9+#])"


S = Skill
NEVER = r"(?!)"      # for entries that only exist as a "closest" match
SKILLS: tuple[Skill, ...] = (
    # ---- languages
    S("Python", _w("python")),
    S("SQL", _w(r"sql"), _w("sql", "sql server", "kql")),
    S("Java", _w("java")),
    S("KQL", _w("kql", "kusto")),
    S("R", r"\b(?-i:R)\b(?=,|\)|/|\?|$| or | and | programming| language)", r"\band R\b"),
    S("C++", r"(?<![a-z0-9])c\+\+"),
    S("Go", r"\bgolang\b|\b(?-i:Go)\b(?=[,;)/?]|\.?$| or | and | a plus| is a| experience| preferred| programming)|\bgo (?:experience|developer|programming|language|services?|code)\b", r"\bgolang\b", closest="Java"),
    S("Rust", _w("rust")),
    S("Scala", _w("scala"), closest="Java"),
    S("TypeScript or JavaScript", _w("typescript", "javascript", r"(?<!you )(?<!to )(?<!would )(?<!they )react(?:\.js)?(?! (?:to|when|if|under|like|in a|well)\b)", r"next\.js", r"node(?:\.js)?")),
    # ---- models and LLMs
    S("Large language models", _w("llms?", "large language models?", "foundation models?", "genai", "generative ai", "gpt(?:-?\\d\\w?)?"), r"\bLLMs?\b|large language model"),
    S("Agents", _w("agents?", "agentic", "multi-agent", "tool[- ]calling", "function[- ]calling", "autonomous workflows?"), r"\bagents?\b|tool calling", prefer="agent-orchestration-system"),
    S("Retrieval-augmented generation", _w("rag", "retrieval[- ]augmented(?: generation)?", "semantic search", "hybrid search"), r"\bRAG\b|retrieval-augmented|hybrid search"),
    S("Vector databases", _w("vector (?:databases?|stores?|search|dbs?)", "pinecone", "weaviate", "qdrant", "milvus", "chroma(?:db)?", "pgvector", "faiss", "embeddings?"), r"vector database|embeddings?", prefer="hnsw-vector-database"),
    S("Agent frameworks (LangChain and similar)", _w("langchain", "langgraph", "llama-?index", "crewai", "autogen", "haystack"), r"\blangchain\b", closest="Agents"),
    S("Model Context Protocol", _w("mcp", "model context protocol")),
    S("Claude or Anthropic", _w("claude", "anthropic")),
    S("OpenAI API", _w("openai"), r"openai"),
    S("Fine-tuning", _w("fine[- ]?tun(?:e|ing)", "lora", "qlora", "peft", "post-training"), r"fine-tun|\bLoRA\b"),
    S("LLM evaluation", _w("evals?", "evaluation (?:frameworks?|harness(?:es)?|pipelines?|suites?)", "llm evaluation", "model evaluation", "offline evaluation", "benchmarks?", "benchmarking"), r"LLM evaluations|evaluation", prefer="llm-eval-harness"),
    S("Prompt engineering", _w("prompt(?:ing)?(?: engineering| design)?", "prompts")),
    S("Human oversight and guardrails", _w("human[- ]in[- ]the[- ]loop", "guardrails?", "ai safety", "responsible ai"), r"human approval", prefer="agent-orchestration-system"),
    S("Model serving", _w("vllm", "triton", "tensorrt(?:-llm)?", "model serving", "inference (?:serving|optimization|infrastructure)", "low-latency inference"), r"\bvLLM\b", closest="LLM gateway and routing"),
    S("LLM gateway and routing", _w("llm gateway", "model routing", "ai gateway"), r"routes LLM requests"),
    S("PyTorch", _w("pytorch", "torch"), r"trained (?:with|in) PyTorch", closest="Transformers and deep learning"),
    S("TensorFlow or JAX", _w("tensorflow", "keras", "jax"), closest="Transformers and deep learning"),
    S("Transformers and deep learning", _w("deep learning", "neural networks?", "transformers?", "hugging ?face"), r"deep learning|transformer", prefer="lora-finetuning-from-scratch"),
    S("scikit-learn", _w("scikit-learn", "sklearn", "xgboost", "lightgbm")),
    S("pandas and NumPy", _w("pandas", "numpy"), r"pandas|numpy"),
    S("Machine learning", _w("machine learning", "ml models?", "ml systems?", "ml pipelines?", "predictive model(?:s|ing)?", "ml", "applied ai", "ai/ml"), r"machine learning"),
    S("Natural language processing", _w("nlp", "natural language processing")),
    S("Computer vision", _w("computer vision", "image (?:recognition|classification)", "opencv")),
    S("Reinforcement learning", _w("reinforcement learning", "rlhf")),
    S("Recommender systems", _w("recommend(?:er|ation) (?:systems?|engines?)", "personali[sz]ation"), r"recommender"),
    S("Anomaly detection", _w("anomaly detection", "outlier detection"), r"lane-churn detection|anomaly detection", prefer="gpu-fleet-telemetry-monitor"),
    S("Fraud detection", _w("(?:anti-?)?fraud(?: detection| prevention)?", "money laundering", "aml"), r"fraud detection|finds fraud", prefer="banking-transaction-fraud-engine"),
    S("Time series and forecasting", _w("time[- ]series", "forecasting"), r"time series|forecasting"),
    S("Feature engineering", _w("feature engineering")),
    S("Statistics", _w("statistics", "statistical (?:analysis|model(?:s|ing)?|methods)"), r"statistical analysis|statistics"),
    S("A/B testing", _w("a/b test(?:s|ing)?", "experimentation", "causal inference"), r"a/b test", closest="LLM evaluation"),
    S("Geospatial data", _w("geospatial", "gis", "gps", "gnss", "maps? data", "location data"), r"geospatial|gnss"),
    S("Optimization", _w("optimi[sz]ation (?:problems?|algorithms?|models?)", "operations research", "constraint (?:solving|programming)"), r"optimization"),
    # ---- MLOps and platform
    S("MLOps and monitoring", _w("mlops", "model monitoring", "(?:data|model|concept) drift", "ml(?:-| )?ops", "productioni[sz](?:e|ing) (?:ml |machine learning )?models?"), r"mlops|model drift", prefer="ml-drift-detection-monitor"),
    S("Experiment tracking", _w("mlflow", "weights (?:&|and) biases", "wandb"), r"mlflow", closest="LLM evaluation"),
    S("CI/CD", _w("ci/?cd", "continuous (?:integration|delivery|deployment)", "github actions", "jenkins"), r"CI/CD"),
    S("Git", _w("git"), r"\bGit\b"),
    S("Docker", _w("docker", "containers?", "containeri[sz](?:ed|ation)"), r"docker"),
    S("Kubernetes", _w("kubernetes", "k8s", "eks", "gke", "aks", "helm"), r"kubernetes"),
    S("Terraform", _w("terraform", "infrastructure[- ]as[- ]code", "pulumi", "cloudformation"), r"terraform", closest="Kubernetes"),
    S("Observability", _w("observability", "prometheus", "grafana", "datadog", "opentelemetry", "monitoring and alerting"), r"prometheus|observability|telemetry analysis", prefer="llm-gateway-fallback-routing"),
    S("Automated testing", _w("unit test(?:s|ing)?", "test automation", "automated test(?:s|ing)?", "tdd", "test coverage"), r"unit tests|test coverage"),
    S("Security practices", _w("security (?:best practices|vulnerabilit(?:y|ies)|reviews?)", "vulnerability (?:management|scanning)", "snyk", "sonarqube", "devsecops"), r"security vulnerabilities"),
    # ---- data
    S("Data pipelines", _w("data pipelines?", "etl", "elt", "data engineering", "data ingestion"), r"data pipelines|pipeline in Python|ETL"),
    S("Streaming", _w("streaming", "real[- ]time (?:data|pipelines?|processing|systems?)", "event[- ]driven", "stream processing"), r"streaming"),
    S("Kafka", _w("kafka", "kinesis", "redpanda"), r"kafka", closest="Pub/Sub"),
    S("Pub/Sub", _w("pub/?sub"), r"Pub/Sub"),
    S("Spark", _w("spark", "pyspark"), r"\bspark\b", closest="Streaming"),
    S("Flink or Beam", _w("flink", "beam", "dataflow"), r"\bflink\b|\bbeam\b", closest="Streaming"),
    S("Workflow orchestration", _w("airflow", "dagster", "prefect", "workflow orchestration", "orchestration"), r"load-orchestration|orchestration"),
    S("dbt", _w("dbt"), closest="Schema and data contracts"),
    S("Snowflake, BigQuery or Redshift", _w("snowflake", "bigquery", "redshift", "data warehous(?:e|es|ing)"), r"snowflake|bigquery|redshift", closest="SQL"),
    S("Databricks", _w("databricks", "delta lake", "lakehouse"), closest="Data pipelines"),
    S("Schema and data contracts", _w("schema (?:evolution|design|management|migrations?)", "data contracts?", "data model(?:s|ing)?"), r"data contracts|schema change|data modeling"),
    S("Data quality", _w("data quality", "data validation", "data governance", "lineage"), r"data quality|lineage"),
    S("Data migration", _w("data migrations?", "system migrations?", "customer onboarding", "data integration"), r"migration", prefer="enterprise-data-migration-validator"),
    # ---- cloud and stores
    S("AWS", _w("aws", "amazon web services", "s3", "lambda", "ec2"), r"\bAWS\b"),
    S("Google Cloud", _w("gcp", "google cloud(?: platform)?"), r"\bGCP\b|Google Cloud"),
    S("Azure", _w("azure"), r"azure"),
    S("Managed ML platforms", _w("sagemaker", "vertex ai", "bedrock", "azure (?:ml|openai|ai foundry)"), r"sagemaker|vertex ai|bedrock", closest="Google Cloud"),
    S("PostgreSQL", _w("postgres(?:ql)?"), r"postgresql"),
    S("MySQL or SQL Server", _w("mysql", "sql server", "mssql"), r"mysql|sql server"),
    S("NoSQL", _w("nosql", "mongodb", "dynamodb", "cassandra"), r"mongodb"),
    S("Redis", _w("redis")),
    S("Elasticsearch", _w("elasticsearch", "opensearch"), closest="Retrieval-augmented generation"),
    S("Graph databases", _w("neo4j", "graph databases?", "knowledge graphs?"), closest="Vector databases"),
    # ---- services
    S("API development", _w("rest(?:ful)?(?: apis?)?", "apis?", "fastapi", "flask", "backend (?:services?|development|engineering|systems?)"), r"FastAPI|\bAPI\b", prefer="llm-gateway-fallback-routing"),
    S("Django", _w("django")),
    S("Microservices", _w("microservices?", "distributed systems?", "service[- ]oriented"), r"microservices"),
    S("GraphQL or gRPC", _w("graphql", "grpc"), closest="API development"),
    S("Power BI", _w("power ?bi"), r"power bi"),
    S("Tableau or Looker", _w("tableau", "looker"), r"tableau|looker", closest="Power BI"),
    S("GPU and CUDA", _w("cuda", "gpus?", "gpu (?:programming|optimization)"), r"CUDA|GPUs?"),
    # ---- how the work gets done
    S("Working directly with customers", _w("customer[- ]facing", "client[- ]facing", "(?:work|partner|collaborate|embed)(?:ing|ed)? (?:directly |closely )?with (?:customers?|clients?|enterprise)", "customer engagements?", "on[- ]site with", "forward[- ]deployed"), r"embedded with (?:a )?customers?", closest="Forward deployed style projects", group="people"),
    S("Forward deployed style projects", NEVER, r"forward deployed engineer would|customer onboarding", group="people"),
    S("Stakeholder communication", _w("stakeholders?", "communicat(?:e|ion)(?: skills)?", "cross[- ]functional", "non-technical audiences?", "executives?"), r"stakeholders|gave management", group="people"),
    S("Mentoring", _w("mentor(?:s|ing|ship)?", "coach(?:ing)?", "lead(?:ing)? (?:a team|engineers)"), r"mentoring", group="people"),
    S("Technical writing", _w("documentation", "technical writing", "runbooks?", "sops?", "playbooks?"), r"SOPs|troubleshooting guides", group="people"),
    S("Incident response", _w("incident (?:response|management)", "on[- ]call", "root[- ]cause(?: analysis)?", "troubleshoot(?:ing)?", "debug(?:ging)?"), r"root-cause|incidents end to end", group="people"),
    S("Shipping to production", _w("production(?:[- ](?:grade|ready|systems?|environments?|deployments?|scale))?", "ship(?:ping|ped)?", "end[- ]to[- ]end ownership", "0 to 1", "zero to one"), r"production releases|in production|production clusters", group="people"),
    # ---- domains
    S("Retail or supply chain", _w("retail", "supply chain", "logistics", "e-?commerce"), r"store orders|supply chain", group="domain"),
    S("Healthcare data", _w("health ?care", "fhir", "hl7", "hipaa", "clinical", "ehr"), r"FHIR|clinical", group="domain"),
    S("Financial services", _w("financial services", "fintech", "banking", "payments", "capital markets"), r"fintech|banking", closest="Revenue and finance data", group="domain"),
    S("Revenue and finance data", NEVER, r"finance teams", group="domain"),
)

BY_LABEL = {s.label: s for s in SKILLS}

# names of products. Asked about one of these, "something like it" is not a yes
PRODUCTS = re.compile(_w(
    "airflow", "dagster", "prefect", "pinecone", "weaviate", "qdrant", "milvus", "chroma(?:db)?", "pgvector", "faiss", "langchain", "langgraph", "llama-?index", "crewai", "autogen", "haystack", "openai", "claude", "anthropic",
    "gpt(?:-?\\d\\w?)?", "vllm", "triton", "tensorrt(?:-llm)?", "pytorch", "torch", "tensorflow", "keras", "jax", "hugging ?face", "scikit-learn", "sklearn", "xgboost", "lightgbm", "pandas", "numpy", "opencv", "mlflow", "wandb", "github actions",
    "jenkins", "docker", "kubernetes", "eks", "gke", "aks", "helm", "terraform", "pulumi", "cloudformation", "prometheus", "grafana", "datadog", "opentelemetry", "snyk", "sonarqube", "kafka", "kinesis", "redpanda", "spark", "pyspark", "flink", "beam",
    "dataflow", "dbt", "snowflake", "bigquery", "redshift", "databricks", "delta lake", "s3", "lambda", "ec2", "sagemaker", "vertex ai", "bedrock", "postgres(?:ql)?", "mysql", "sql server", "mssql", "mongodb", "dynamodb", "cassandra", "redis",
    "elasticsearch", "opensearch", "neo4j", "fastapi", "flask", "django", "graphql", "grpc", "power ?bi", "tableau", "looker", "cuda", "react(?:\\.js)?", "next\\.js", "node(?:\\.js)?", "typescript", "javascript", "java", "python", "rust", "scala", "golang"), re.I)
ALIAS = {"sklearn": "scikit-learn", "postgres": "postgresql", "torch": "pytorch", "powerbi": "power bi", "pyspark": "spark", "mssql": "sql server"}

# things only a person can settle, and which of my answers (portfolio/answers.py) settles each one
ASK_PATTERNS: tuple[tuple[str, str, str], ...] = (
    ("Visa sponsorship", r"\b(?:visas?|sponsor(?:ship|ed|s)?|work authori[sz]ation|authori[sz]ed to work|citizens?(?:hip)?|green card|permanent residents?|h-?1b)\b", "visa"),
    ("Office days", r"\b(?:in[- ]office|in[- ]person|hybrid|on-?site|days? (?:a|per) week|remote|return to office)\b", "setup"),
    ("Relocation", r"\brelocat(?:e|ion|ing)\b", "relocate"),
    ("Contract terms", r"\b(?:contract(?:[- ]to[- ]hire| (?:role|position|length|duration))|c2c|corp[- ]to[- ]corp|w-?2|1099|months? contract|full[- ]time)\b", "contract"),
    ("Start date", r"\b(?:immediate (?:start|joiners?)|start (?:date|immediately)|notice period|asap)\b", "start"),
    ("Pay", r"\b(?:salary|compensation|base pay|pay range|hourly rate)\b", "salary"),
    ("Travel", r"\btravel(?:ing|ling)?\b", "travel"),
    ("Security clearance", r"\b(?:security clearance|ts/sci|secret clearance|clearance)\b", "clearance"),
)

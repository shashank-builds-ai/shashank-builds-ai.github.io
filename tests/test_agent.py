"""The agent answers from the record, refuses what is not in it, and asks before it acts."""

import boot  # noqa: F401
import pytest
from navigator import Navigator, read_posting

from portfolio.corpus import documents
from portfolio.recordings import SAMPLE_POST


@pytest.fixture()
def nav(tmp_path):
    return Navigator(documents(), db_path=str(tmp_path / "agent.db"))


ANSWERS = [
    ("What did he do at Google?", "google"), ("What does he do at Walmart?", "walmart"), ("What was his job at Microsoft?", "microsoft"),
    ("What happened to recall on Google Maps?", "google"), ("Does he know Kubernetes?", "walmart"), ("Has he worked with LLMs in production?", "google"),
    ("Can he do incident response?", "microsoft"), ("Does he mentor people?", "microsoft"), ("What is his degree?", "education"),
    ("Is he certified?", "education"), ("Where is he based?", "profile"), ("How many years of experience?", "profile"),
    ("Has he built RAG systems?", "rag-hybrid-search-pipeline"), ("Has he built agents?", "agent-orchestration-system"), ("What is MCP?", "mcp-server-toolkit"),
    ("Has he done data migration?", "walmart"), ("Does he write tests?", "walmart"), ("What is his current job?", "walmart"),
    ("Which cloud platforms does he know?", "profile"), ("Does he have experience with Power BI?", "microsoft"),
]
REFUSALS = ["What are his salary expectations?", "Does he need visa sponsorship?", "Can he do computer vision?", "What is his favourite food?", "Has he used Kafka?", ""]


@pytest.mark.parametrize("question, source", ANSWERS)
def test_answers_come_from_the_right_place(nav, question, source):
    run = nav.ask(question)
    assert not run["answer"]["refused"], question
    assert run["answer"]["citations"][0]["source"] == source
    assert run["checked"]["passed"] == run["checked"]["quotes"] >= 1


@pytest.mark.parametrize("question", REFUSALS)
def test_refuses_what_the_record_does_not_cover(nav, question):
    assert nav.ask(question)["answer"]["refused"]


def test_a_missing_skill_names_the_closest_real_one(nav):
    missing = nav.ask("Does he know Kafka?")["answer"]["missing"][0]
    assert missing["label"] == "Kafka" and missing["closest"]["label"] == "Pub/Sub"


def test_matching_is_honest_about_gaps(nav):
    run = nav.match(SAMPLE_POST)
    status = {r["label"]: r["status"] for r in run["results"]}
    assert status["Python"] == "work" and status["Vector databases"] == "project" and status["AWS"] == "listed"
    assert status["PyTorch"] == status["Terraform"] == status["Kafka"] == "gap"
    assert run["checked"]["passed"] == run["checked"]["quotes"]


def test_years_and_degrees_are_not_inflated(nav):
    run = nav.match("Staff ML Engineer. 8+ years of experience. PhD in computer science required. Python.")
    status = {r["label"]: r["status"] for r in run["results"]}
    assert status["8+ years of experience"] == "gap" and status["PhD"] == "gap"


def test_nothing_is_sent_without_approval(nav):
    run = nav.match(SAMPLE_POST)
    assert run["status"] == "waiting_approval" and "mailto" not in run
    assert run["trail"][-1]["kind"] == "approval_requested"
    done = nav.decide(run["run_id"], "approve")
    assert done["status"] == "completed" and done["mailto"].startswith("mailto:shashank.n.aiml@gmail.com?")


def test_rejecting_skips_the_email(nav):
    run = nav.match(SAMPLE_POST)
    done = nav.decide(run["run_id"], "reject")
    assert done["status"] == "completed" and "mailto" not in done
    assert done["steps"][-1]["status"] == "skipped"


def test_an_edit_is_kept_and_audited(nav):
    run = nav.match(SAMPLE_POST)
    done = nav.decide(run["run_id"], "edit", "Hello there")
    assert "Hello%20there" in done["mailto"]
    assert "step_edited" in [e["kind"] for e in done["trail"]]


@pytest.mark.parametrize("text", ["", "hello", "🚗" * 50, "{previous_output} {step:read}", "Requirements:\n" * 300, "<script>alert(1)</script> Python"])
def test_odd_input_does_not_break_the_run(nav, text):
    assert nav.match(text)["status"] == "waiting_approval"


def test_reading_a_post():
    post = read_posting("Senior Machine Learning Engineer\n• 5+ years with Python\n• We are an equal opportunity employer\n• R and Go a plus")
    assert post["title"] == "Senior Machine Learning Engineer" and post["years"] == 5
    assert {"Python", "R", "Go"} <= {a["label"] for a in post["asks"]}

"""The agent answers from the record, refuses what is not in it, and asks before it acts."""

from datetime import date
from pathlib import Path

import boot  # noqa: F401
import pytest
from navigator import Navigator, read_posting
from questions import Questions

from portfolio.answers import ANSWERS, OPEN, TOPICS, recruiters
from portfolio.content import PROJECTS, WORDS, Newer
from portfolio.corpus import documents
from portfolio.recordings import SAMPLE_POST


KNOWN = tuple(Newer(repo, name, does, 10, date(2026, 12, 23)) for repo, (name, does) in WORDS.items())


@pytest.fixture()
def nav(tmp_path):
    """The agent with the projects these questions were written for, whatever GitHub holds this week."""
    return Navigator(documents(KNOWN), db_path=str(tmp_path / "agent.db"))


def came_back(answer):
    """What an answer was made of, in the words of recruiter_questions.txt."""
    repos = {p.repo for p in (*PROJECTS, *KNOWN)}
    said = ["project" if c.get("id") in repos else c["id"] if c["status"] == "answer" else "skill" if "lead" in c else "quote" for c in answer["citations"]]
    return sorted({*said, *(["gap"] if answer["missing"] else [])}) or ["no"]


def test_recruiters_get_the_right_answer(nav):
    """Every known question, in plain, rushed and misspelled English."""
    asked, wrong = 0, []
    for want, question in recruiters():
        asked += 1
        run = nav.ask(question)
        got = came_back(run["answer"])
        if want == "gap":
            right = "gap" in got
        elif want == "quote":
            right = got == ["quote"]
        else:
            right = got == sorted(set(want.split("+")))
        if not right or run["checked"]["passed"] != run["checked"]["quotes"]:
            wrong.append(f"[{want}] {question} -> {got}")
    assert asked > 1700 and not wrong, "\n".join(wrong)


def test_most_questions_nobody_expected_are_answered_or_one_click_away(nav):
    """Questions kept apart from everything the agent learned from. Half are easy, and some would puzzle a person."""
    ask, want, asked, right, close = {a.id: a.ask for a in ANSWERS}, "", 0, 0, 0
    known = {q for _, q in recruiters()}
    for line in (Path(__file__).parent / "unseen_questions.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            want = line.strip("[]")
        elif line and not line.startswith("#"):
            assert line not in known, f"the agent has been shown this one: {line}"
            answer = nav.ask(line)["answer"]
            asked, hit = asked + 1, set(want.split("+")) <= set(came_back(answer))
            right, close = right + hit, close + (not hit and ask.get(want) in (answer.get("near") or []))
    assert asked > 100 and right / asked > .65 and (right + close) / asked > .8, (asked, right, close)


def test_the_listed_questions_do_not_need_the_word_table(nav):
    """A visitor's browser may not get it."""
    nav.record.questions = Questions(nav.record.answers, [c.text for c in nav.record.chunks])
    for a in ANSWERS:
        if a.topic:
            assert a.id in came_back(nav.ask(a.ask)["answer"]), a.ask


def test_every_question_on_the_page_gets_its_own_answer(nav):
    listed = [a for a in ANSWERS if a.topic]
    assert len(listed) > 50 and {a.topic for a in listed} == set(TOPICS)
    for a in ANSWERS:
        for wording in (a.ask, *a.like):
            found = nav.record.questions.find(wording)[0]
            assert a.id in [f["id"] for f in found] or not a.topic, f"{a.id}: {wording} -> {[f['id'] for f in found]}"


@pytest.mark.parametrize("question, says", [
    ("Does he need a visa?", "need visa sponsorship"), ("When can he start?", "two weeks' notice"), ("What salary does he want?", "depends on the role"),
    ("Remote or hybrid?", "remote, hybrid in New York, or on-site in New York"), ("Would he relocate?", "anywhere in the US"), ("Is he open to C2C?", "full-time roles and to contracts, on W2 or corp-to-corp"),
    ("Why is he leaving?", "build AI systems with customers"),
])
def test_what_only_i_can_say_is_said_as_i_said_it(nav, question, says):
    quote = nav.ask(question)["answer"]["citations"][0]
    assert says in quote["quote"] and quote["title"] == "My own answer"


@pytest.mark.parametrize("id_", [o[0] for o in OPEN if o[0] != "skill-years"])
def test_open_questions_claim_nothing(nav, id_):
    said = nav.record.answer(id_)
    assert said["open"] and said["quote"].startswith("My record doesn't cover") and "shashank.n.aiml@gmail.com" in said["quote"]


def test_one_message_can_ask_several_things(nav):
    run = nav.ask("Please share visa status, current location, notice period and expected rate")
    assert [c["id"] for c in run["answer"]["citations"]] == ["visa", "where", "start", "salary"]


def test_a_product_that_is_not_on_the_record_is_not_a_yes(nav):
    for name, closest in (("Airflow", "workflow orchestration"), ("Pinecone", "vector databases"), ("PyTorch", "transformers and deep learning")):
        answer = nav.ask(f"Do you know {name}?")["answer"]
        assert not answer["citations"] and answer["missing"][0]["label"] == name and answer["missing"][0]["closest"]["label"].lower() == closest


def test_no_answer_offers_the_nearest_questions(nav):
    answer = nav.ask("What car do you drive to work?")["answer"]
    assert answer["refused"] and not answer["citations"] and answer["near"]
    assert nav.ask("Do you know Salesforce?")["answer"]["about"] == "Salesforce"
    assert nav.ask("")["answer"]["refused"]


def test_a_job_post_gets_my_answers_too(nav):
    run = nav.match("ML Engineer. Python. Hybrid, 3 days a week. No visa sponsorship available. 25% travel.")
    people = {p["label"]: p for p in run["reading"]["people"]}
    assert "need visa sponsorship" in people["Visa sponsorship"]["quote"] and people["Travel"]["open"]
    assert "talk through travel" in run["note"] and "visa" not in run["note"].lower()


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

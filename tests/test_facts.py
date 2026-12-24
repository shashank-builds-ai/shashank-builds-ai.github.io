"""Nothing on the site may say more than the resume and the repositories do."""

import re
from pathlib import Path

import pytest

from portfolio.answers import ANSWERS
from portfolio.content import CERTS, EDUCATION, GROUPS, JOBS, LATEST, NEWER, PROJECTS, SKILLS, TESTED_ON, _newer, total_tests
from portfolio.corpus import DETAIL, WORK

RESUME = " ".join((Path(__file__).parent / "resume.txt").read_text().split())
NUMBERS = re.compile(r"\d[\d,]*(?:\.\d+)?%?")


def test_every_career_number_is_on_the_resume():
    said = [" ".join([job.headline, job.summary, *(a + " " + b for a, b in job.figures), *(w.title + " " + w.how for w in job.work)]) for job in JOBS.values()]
    said += [d["text"] for d in WORK]
    for text in said:
        for number in NUMBERS.findall(text):
            assert number.strip("%,") in RESUME, f"{number} is not on the resume: {text[:80]}"


def _id(company):
    return next(key for key, job in JOBS.items() if job.company == company)


def test_jobs_come_in_the_order_of_the_resume():
    order, history = [job.company for job in JOBS.values()], RESUME[RESUME.index("PROFESSIONAL EXPERIENCE"):]
    assert order == sorted(order, key=lambda name: history.index(f"{name} {JOBS[_id(name)].dates.split(' –')[0]}")) == ["Walmart Global Tech", "Google", "Microsoft"]
    assert [d["source"] for d in WORK if d["source"] in JOBS] == list(JOBS)


def test_every_bullet_of_the_resume_is_on_the_site():
    bullets = {"walmart": 5, "google": 4, "microsoft": 3}
    assert {key: len(job.work) for key, job in JOBS.items()} == bullets


@pytest.mark.parametrize("job", JOBS.values(), ids=JOBS)
def test_jobs_match_the_resume(job):
    assert job.company in RESUME
    assert job.title in RESUME
    start, end = job.dates.split(" – ")
    assert start in RESUME and end.lower() in RESUME.lower()


def test_education_and_certificates_match():
    assert EDUCATION[0] in RESUME and EDUCATION[1] in RESUME
    for name, _ in CERTS:
        assert name in RESUME


def test_listed_skills_come_from_the_resume_or_the_repositories():
    evidence = (RESUME + " ".join(DETAIL.values())).lower()
    words = {"agents": "agent", "rag": "rag", "streaming": "stream", "gnss and geospatial data": "gnss", "time series": "time", "feature engineering": "feature engineering"}
    for _, names in SKILLS:
        for name in names:
            assert words.get(name.lower(), name.lower().split(" (")[0]) in evidence, name


def test_projects_add_up():
    assert all(p.problem for p in PROJECTS) and len({p.problem for p in PROJECTS}) == 26
    assert len(PROJECTS) == 26 and len({p.repo for p in PROJECTS}) == 26
    assert {p.group for p in PROJECTS} == {g for g, _ in GROUPS}
    assert set(DETAIL) >= {p.repo for p in PROJECTS}


def test_the_last_look_at_github_is_what_the_page_says():
    seen = LATEST["projects"]
    assert {p.repo for p in PROJECTS} <= set(seen) and len(PROJECTS) + len(NEWER) == len(seen)
    assert total_tests() == sum(p["tests"] for p in seen.values()) > 1000 and TESTED_ON.endswith(LATEST["checked"][:4])
    assert all(p.does.endswith(".") and len(p.does) < 150 for p in NEWER)


def test_a_project_nobody_has_seen_before_can_join_by_itself():
    seen = {"tests": 12, "commit": "abc", "updated": "2099-01-04", "about": "Attacks a model on purpose, and keeps score."}
    first, second = _newer({"projects": {**LATEST["projects"], "llm-red-team-kit": seen, "MLOps_kv-store": {**seen, "updated": "2099-01-03"}}})[:2]
    assert (first.repo, first.name, first.tests) == ("llm-red-team-kit", "LLM red team kit", 12) and first.does == "Attacks a model on purpose, and keeps score."
    assert second.name == "MLOps KV store"


def test_each_project_is_named_by_the_kind_of_work():
    kinds = [w.kind for job in JOBS.values() for w in job.work]
    assert len(set(kinds)) == 12 and all(len(k.split()) <= 3 for k in kinds)


def test_no_number_in_my_answers_is_new():
    """Every figure in a prepared answer is on the resume or was counted on GitHub."""
    counted = {str(len(PROJECTS)), str(len(PROJECTS) + len(NEWER)), f"{total_tests():,}", str(sum(p.group == "business" for p in PROJECTS)), "8.71%"}
    for a in ANSWERS:
        for number in NUMBERS.findall(a.say):
            assert number.strip("%,") in RESUME or number.strip(",") in counted, f"{number} in {a.id!r}: {a.say[:80]}"

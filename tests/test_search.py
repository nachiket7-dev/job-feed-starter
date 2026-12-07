import asyncio
import json
from urllib.parse import urlencode

from app import app
from jobfeed.feed import fresher_feed, load, search

SAMPLE_JOBS = [
    {
        "id": "1",
        "title": "Data Analyst",
        "company": "Acme Labs",
        "city": "Pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
        "url": "https://x/1",
    },
    {
        "id": "2",
        "title": "DATA ANALYST",
        "company": "Acme Labs",
        "city": "pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
        "url": "https://x/1?utm_source=feed",
    },
    {
        "id": "3",
        "title": "Senior Data Analyst",
        "company": "Orbit Retail",
        "city": "PUNE",
        "experience": "3-5 years",
        "posted_on": "2026-11-25",
        "url": "https://x/3",
    },
    {
        "id": "4",
        "title": "Backend Engineer",
        "company": "Quanta AI",
        "city": "bangalore",
        "experience": "1-3 years",
        "posted_on": "2026-11-20",
        "url": "https://x/4",
    },
    {
        "id": "5",
        "title": "Junior Data Analyst",
        "company": "Kite Finance",
        "city": "Delhi",
        "experience": "Fresher",
        "posted_on": "2026-11-28",
        "url": "https://x/5",
    },
]


def _asgi_get(path, params=None):
    """Send an in-process ASGI GET request to the FastAPI app without external HTTP clients."""
    query = urlencode(params or {}).encode("utf-8")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": query,
        "headers": [],
        "server": ("testserver", 80),
    }
    status_code = None
    body_chunks = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            body_chunks.append(message.get("body", b""))

    asyncio.run(app(scope, receive, send))
    return status_code, json.loads(b"".join(body_chunks).decode("utf-8"))


def test_search_filters_by_normalized_city_and_role():
    res = search(SAMPLE_JOBS, city="bangalore", role_contains="backend")
    assert [j["id"] for j in res] == ["4"]
    assert res[0]["city"] == "Bengaluru"


def test_search_sorts_newest_first_and_respects_fresher_only():
    fresher_res = search(SAMPLE_JOBS, role_contains="analyst", fresher_only=True)
    assert [j["id"] for j in fresher_res] == ["5", "1"]
    assert [j["city"] for j in fresher_res] == ["New Delhi", "Pune"]

    all_res = search(SAMPLE_JOBS, role_contains="analyst", fresher_only=False)
    assert [j["id"] for j in all_res] == ["5", "3", "1"]


def test_search_ignores_blank_filters():
    res = search(SAMPLE_JOBS, city="   ", role_contains="")
    assert [j["id"] for j in res] == ["5", "4", "1"]


def test_fresher_feed_on_dataset_includes_0_to_2_and_1_to_3():
    feed = fresher_feed(load())
    experiences = {j["experience"] for j in feed}
    assert "0-2 yrs" in experiences
    assert "1-3 years" in experiences
    assert "3-5 years" not in experiences
    assert "5+ years" not in experiences


def test_http_jobs_endpoint():
    status, body = _asgi_get("/health")
    assert status == 200
    assert body == {"status": "ok"}

    status, data = _asgi_get("/jobs", {"city": "Pune", "q": "analyst"})
    assert status == 200
    assert len(data) > 0
    assert all(j["city"] == "Pune" for j in data)
    assert all("analyst" in j["title"].lower() for j in data)
    dates = [j["posted_on"] for j in data]
    assert dates == sorted(dates, reverse=True)

    status, alias_data = _asgi_get("/jobs", {"city": "bangalore"})
    assert status == 200
    assert len(alias_data) > 0
    assert all(j["city"] == "Bengaluru" for j in alias_data)

    status, all_data = _asgi_get("/jobs", {"city": "Pune", "q": "analyst", "fresher_only": "false"})
    assert status == 200
    assert len(all_data) >= len(data)

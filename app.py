"""HTTP API exposing the fresher job feed search."""
from fastapi import FastAPI

from jobfeed.feed import load, search

app = FastAPI(title="Job Feed API", description="Fresher job feed search API")


@app.get("/")
def root():
    return {
        "service": "job-feed-api",
        "endpoints": {
            "jobs": "/jobs?city=Pune&q=analyst&fresher_only=true",
            "health": "/health",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/jobs")
def list_jobs(city: str | None = None, q: str | None = None, fresher_only: bool = True):
    """Search jobs by normalized city, role substring, and fresher eligibility, sorted newest first."""
    return search(load(), city=city, role_contains=q, fresher_only=fresher_only)

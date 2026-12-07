"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from pathlib import Path

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "jobs.json"


def load(path="data/jobs.json"):
    target = Path(path)
    if path == "data/jobs.json" and not target.exists():
        target = DEFAULT_DATA_PATH
    with open(target, encoding="utf-8") as f:
        return json.load(f)


def _clean_ws(value):
    return " ".join((value or "").strip().split())


def normalize_city(city):
    c = _clean_ws(city)
    if not c:
        return ""
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    seen, out = set(), []
    for j in jobs:
        k = (_clean_ws(j.get("company")).lower(), _clean_ws(j.get("title")).lower(), normalize_city(j.get("city")).lower())
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter and deduplicate jobs, returning matches sorted newest first."""
    items = [
        dict(j, city=normalize_city(j.get("city")))
        for j in dedupe(jobs)
        if not fresher_only or is_fresher(j)
    ]
    target_city = normalize_city(city) if city and city.strip() else None
    role_query = role_contains.strip().lower() if role_contains and role_contains.strip() else None

    out = [
        j
        for j in items
        if (not target_city or j["city"] == target_city)
        and (not role_query or role_query in (j.get("title") or "").lower())
    ]
    out.sort(key=lambda j: j.get("posted_on") or "", reverse=True)
    return out

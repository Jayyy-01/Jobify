
import requests
from django.core.cache import cache
from django.utils.html import strip_tags

ARBEITNOW_API_URL = "https://www.arbeitnow.com/api/job-board-api"


def fetch_arbeitnow_jobs():

    cached_jobs = cache.get("arbeitnow_jobs")

    if cached_jobs is not None:
        return cached_jobs

    try:
        response = requests.get(ARBEITNOW_API_URL, timeout=10)

        response.raise_for_status()

        data = response.json()
        jobs = data.get("data", [])

        cache.set("arbeitnow_jobs", jobs, 900)

        return jobs

    except requests.RequestException as error:
        print("Arbeitnow API error:", error)
        return []


def search_arbeitnow_jobs(keyword=""):

    jobs = fetch_arbeitnow_jobs()
    keyword = keyword.lower().strip()

    if not keyword:
        return jobs

    matching_jobs = []

    for job in jobs:

        searchable_text = " ".join([
            job.get("title", ""),
            job.get("company_name", ""),
            job.get("location", ""),
            " ".join(job.get("tags", [])),
            " ".join(job.get("job_types", [])),
            strip_tags(job.get("description", ""))
        ]).lower()

        if keyword in searchable_text:
            matching_jobs.append(job)

    return matching_jobs

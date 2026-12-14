from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uuid
import httpx
from datetime import datetime, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {'message': 'Welcome to GeeksforGeeks!'}


@app.post('/api/run')
def run():
    wikimediaDate = (datetime.today() - timedelta(days=1)).strftime('%Y%m%d')
    githubDate = datetime.today().strftime('%Y-%m-%d')
    run_id = uuid.uuid4()
    headers = {
        "User-Agent": "tech-radar/1.0 (dev@localhost)"
    }

    hackernews = httpx.get("https://hn.algolia.com/api/v1/search?tags=front_page")
    lobsters = httpx.get("https://lobste.rs/hottest.json")
    github = httpx.get(f"https://api.github.com/search/repositories?q=created:>{githubDate}&sort=stars&order=desc", headers=headers)
    wikimedia = httpx.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Python_(programming_language)/daily/{wikimediaDate}/{wikimediaDate}", headers=headers)


    return {
        "run_id": run_id,
        "hackernews": hackernews.json(),
        "lobsters": lobsters.json(),
        "github": github.json(),
        "wikimedia": wikimedia.json()
    }

import time
import requests
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from recommender import ContentBasedRecommender

GUTENDEX_BASE = "https://gutendex.com/books/"
DEFAULT_PAGES = 20   
SLEEP_BETWEEN_CALLS = 0.15

app = FastAPI(title="Gutenberg Recommender API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

reco = ContentBasedRecommender()
df = None


def fetch_gutendex_books(pages=DEFAULT_PAGES):
    """
    Downloads books from Gutendex and returns dataframe.
    """
    books = []
    page = 1

    while page <= pages:
        url = f"{GUTENDEX_BASE}?page={page}"
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()

        for b in data.get("results", []):
            authors = b.get("authors", [])
            author_name = authors[0].get("name") if authors else "Unknown"

            subjects = b.get("subjects") or []
            shelves = b.get("bookshelves") or []
            genre = ""
            if isinstance(subjects, list) and len(subjects) > 0:
                genre = subjects[0]
            elif isinstance(shelves, list) and len(shelves) > 0:
                genre = shelves[0]

            books.append({
                "id": str(b.get("id")),
                "title": b.get("title", ""),
                "author": author_name,
                "genre": genre,
                "description": "Project Gutenberg book"
            })

        page += 1
        time.sleep(SLEEP_BETWEEN_CALLS)

    return pd.DataFrame(books)


@app.on_event("startup")
def startup_event():
    global df
    print("🔄 Downloading Gutendex books + training TF-IDF model...")
    df = fetch_gutendex_books(pages=DEFAULT_PAGES)

    if df.empty:
        raise RuntimeError("No books loaded from Gutendex")

    reco.fit(df)
    print(f"✅ Model trained on {len(df)} books.")


@app.get("/")
def home():
    return {
        "status": "ok",
        "trained_books": int(len(df)) if df is not None else 0
    }


@app.get("/recommend")
def recommend(
    book_id: str = Query(...),
    topn: int = Query(6, ge=1, le=30)
):
    try:
        results = reco.recommend(book_id, topn=topn)
        return results.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

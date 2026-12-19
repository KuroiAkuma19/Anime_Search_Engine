import json
import os
import re
import time

import requests
from flask import Flask, abort, redirect, render_template, request

from ir_engine import IRSearchEngine

app = Flask(__name__)

# ---- engines ---------------------------------------------------------------
# Inverted-index engine (BM25F / BM25 / TF-IDF, phrase, boolean, field filters).
print("Building inverted index...")
t0 = time.perf_counter()
ir_engine = IRSearchEngine.from_csv()
print(f"Ready: {ir_engine.index.n_docs} docs in {time.perf_counter() - t0:.1f}s")

# Original sklearn LSA model, kept as a semantic-matching comparison.
legacy_engine = None
try:
    from search_engine import AnimeSearchEngine
    legacy_engine = AnimeSearchEngine.load()
    assert len(legacy_engine.data) == len(ir_engine.data)
except Exception as exc:  # noqa: BLE001
    print(f"LSA model unavailable ({exc}); run `python search_engine.py` to rebuild index.pkl")

MODELS = {
    "bm25f": "BM25F · fielded (default)",
    "bm25": "BM25",
    "tfidf": "TF-IDF · own index",
}
if legacy_engine is not None:
    MODELS["lsa"] = "LSA · semantic (SVD)"

MODEL_NOTES = {
    "bm25f": "BM25F: BM25 computed per field (title x3, genre x2, synopsis x1) with saturation and length normalisation. Supports phrases, boolean and field filters.",
    "bm25": "Okapi BM25 over title + genre + synopsis as one flat text.",
    "tfidf": "Log-tf x idf with cosine normalisation, scored by walking the postings of the from-scratch inverted index.",
    "lsa": "Latent Semantic Analysis: TF-IDF projected to 150 concept dimensions (sklearn). Plain text only - no phrase / boolean / field syntax.",
}

LIMIT_OPTIONS = [
    ("10", "10"),
    ("25", "25"),
    ("50", "50"),
    ("100", "100"),
    ("all", "All documents"),
]

# Persistent poster cache to make loading fast and avoid redundant API hits.
CACHE_FILE = "poster_cache.json"
_image_cache = {}
if os.path.exists(CACHE_FILE):
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            raw_cache = json.load(f)
            _image_cache = {int(k): v for k, v in raw_cache.items() if v}
    except Exception as exc:  # noqa: BLE001
        print(f"Could not load poster cache ({exc})")
        _image_cache = {}


def _save_poster_cache():
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_image_cache, f)
    except Exception:
        pass


def _fetch_poster(anime_id):
    """Look up a poster from Kitsu using the title in the local search index."""
    if anime_id in _image_cache and _image_cache[anime_id]:
        return _image_cache[anime_id]

    url = None
    title_series = ir_engine.data.loc[ir_engine.data["animeID"] == anime_id, "name"]
    if not title_series.empty:
        raw_title = str(title_series.iloc[0]).strip()
        candidates = [raw_title]
        # simplified title candidates (strip subtitles after : or - or ( )
        simplified = re.split(r"[:\-(]", raw_title)[0].strip()
        if simplified and simplified != raw_title:
            candidates.append(simplified)

        for query_title in candidates:
            try:
                response = requests.get(
                    "https://kitsu.io/api/edge/anime",
                    params={"filter[text]": query_title, "page[limit]": 1},
                    timeout=7,
                )
                if response.ok:
                    data = response.json().get("data", [])
                    if data:
                        image_data = data[0]["attributes"].get("posterImage", {})
                        url = (
                            image_data.get("large")
                            or image_data.get("medium")
                            or image_data.get("small")
                            or image_data.get("original")
                        )
                        if url:
                            break
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
                pass

    if url:
        _image_cache[anime_id] = url
        _save_poster_cache()
    return url


def get_all_documents(top_k=None):
    """Return all catalog documents sorted by score/rating."""
    t0 = time.perf_counter()
    df = ir_engine.data[["animeID", "name", "genre", "score"]].copy()
    df = df.sort_values(by="score", ascending=False).reset_index(drop=True)
    n_matches = len(df)
    if top_k is not None and top_k > 0:
        df = df.head(top_k)

    raw = df["score"].fillna(0).tolist()
    top = max(raw) if raw and max(raw) > 0 else 10.0
    records = df.to_dict(orient="records")
    for rec, r in zip(records, raw):
        rec["raw"] = r
        rec["relative"] = max(0.0, r / top)

    info = {
        "mode": "catalog",
        "parsed": "all documents in catalog",
        "n_matches": n_matches,
        "time_ms": (time.perf_counter() - t0) * 1000,
        "notes": [],
        "model": "catalog",
    }
    return records, info


def run_search(query, model, top_k=10):
    """-> (list of result dicts, info dict). Same shape for every model."""
    if model == "lsa":
        t0 = time.perf_counter()
        df = legacy_engine.search(query, top_k=top_k, method="lsa")
        info = {
            "mode": "semantic",
            "parsed": query,
            "n_matches": len(df),
            "time_ms": (time.perf_counter() - t0) * 1000,
            "notes": [],
        }
        raw = df["similarity"].tolist()
    else:
        df, info = ir_engine.search(query, top_k=top_k, model=model)
        raw = df["similarity"].tolist()

    top = max(raw) if raw and max(raw) > 0 else 1.0
    records = df.to_dict(orient="records")
    for rec, r in zip(records, raw):
        rec["raw"] = r
        rec["relative"] = max(0.0, r / top)      # bar width: relative to the best hit
    return records, info


@app.route("/", methods=["GET"])
def home():
    query = request.args.get("q", "").strip()
    model = request.args.get("model", "bm25f")
    limit_str = request.args.get("limit", "10").strip().lower()
    browse_all = request.args.get("browse", "").strip().lower() in ("1", "true", "yes", "all")

    if model not in MODELS:
        model = "bm25f"

    valid_keys = {opt[0] for opt in LIMIT_OPTIONS}
    if limit_str not in valid_keys and not limit_str.isdigit():
        limit_str = "10"

    top_k = None if limit_str == "all" else int(limit_str)

    results, info = None, None
    if browse_all or query == "*":
        results, info = get_all_documents(top_k=top_k)
        if not query and browse_all:
            query = ""
    elif query:
        results, info = run_search(query, model, top_k=top_k)

    return render_template(
        "index.html",
        query=query,
        results=results,
        info=info,
        model=model,
        models=MODELS,
        model_note=MODEL_NOTES.get(model, ""),
        limit=limit_str,
        limit_options=LIMIT_OPTIONS,
        browse_all=browse_all,
        score_label="RATING" if (info and info.get("mode") == "catalog") else ("COSINE" if model == "lsa" else "SCORE"),
    )


@app.route("/health")
def health():
    """Lightweight endpoint for Render health checks and uptime monitors."""
    return "ok", 200


@app.route("/poster/<int:anime_id>")
def poster(anime_id):
    """Resolve one poster separately so a slow image service cannot block search results."""
    image_url = _fetch_poster(anime_id)
    if not image_url:
        abort(404)
    return redirect(image_url)


if __name__ == "__main__":
    app.run(debug=True, port=5001)

# Anime Search Engine

A full-stack Information Retrieval (IR) web app built with **Flask** and a **from-scratch, positional, multi-field inverted index** over 5,000 anime titles (`anime_clean.csv`). Compare fielded **BM25F**, flat **BM25**, **TF-IDF**, and semantic **LSA (SVD)** side by side, complete with boolean logic, exact phrase matching, field filters, and live poster art from Kitsu.

![Anime Search Engine Home Page](docs/images/home.jpg)

---

## Features

- **From-scratch positional inverted index** (`inverted_index.py`) indexing `title`, `genre`, and `synopsis` separately with raw token positions for exact phrase matching.
- **4 Ranking Models** selectable from the UI:
  - **BM25F (default):** fielded BM25 (`title ×3`, `genre ×2`, `synopsis ×1`) with saturation and per-field length normalization.
  - **BM25:** Okapi BM25 over flat combined text (`genre` counted twice).
  - **TF-IDF (own index):** log-tf × idf with cosine normalization, scored by walking postings term-at-a-time.
  - **LSA · semantic (SVD):** TF-IDF projected to 150 concept dimensions via `scikit-learn` (plain text only).
- **Rich Query Language** (`query_parser.py`):
  | Syntax | Example | Behavior |
  | :--- | :--- | :--- |
  | Plain terms | `robots aliens` | Ranked (soft) retrieval |
  | Phrase | `"time travel"` | Positional adjacency hard filter |
  | Field filter | `genre:mecha title:naruto` | Hard filter restricted to one field |
  | Field phrase | `genre:"slice of life"` | Phrase match within a field |
  | Exclusion | `-zombie -genre:comedy` | Must NOT match |
  | Boolean | `(robot OR alien) AND NOT genre:comedy` | Hard boolean filter (`AND`/`OR`/`NOT` uppercase), then ranked |
  | Browse all | `*` or browse toggle | Lists full catalog sorted by rating |
- **Async poster fetching** via `/poster/<anime_id>` using the Kitsu API, persisted in `poster_cache.json` so image lookups never block search latency.
- **Deployment-ready** with `render.yaml`, `/health` endpoint, and Gunicorn configuration.

---

## Architecture

```text
User Query
   │
   ▼
query_parser.py  ──► AST (boolean / phrase / field / exclusion constraints)
   │
   ▼
preprocess.py    ──► Unicode normalize → tokenize → stopwords → Porter stem
   │
   ▼
inverted_index.py (fields: title, genre, synopsis + token positions)
   │  ├── Postings merge (intersect / union / difference) ──► candidate set
   │  └── Term-at-a-time scoring (BM25F / BM25 / TF-IDF)  ──► ranked results
   ▼
app.py (Flask + Gunicorn) ──► templates/index.html + /poster/<id> (Kitsu API)
```

*(When `index.pkl` is present, `search_engine.py` also exposes the optional 150-D LSA semantic model for comparison.)*

### Key Files

| File | Role |
| :--- | :--- |
| `app.py` | Flask web app, model dispatch, `/health`, and Kitsu poster proxy |
| `ir_engine.py` | Coordinates parsing, boolean/phrase filtering, and ranked scoring |
| `inverted_index.py` | Multi-field positional inverted index, postings merge, BM25F/BM25/TF-IDF |
| `preprocess.py` | Configurable text pipeline (`stem`, `stopwords`, `bigrams`) |
| `query_parser.py` | Recursive-descent parser for ranked & boolean query syntax |
| `search_engine.py` | Optional `scikit-learn` TF-IDF + TruncatedSVD (LSA) model |
| `templates/index.html` | Search UI template |
| `anime_clean.csv` | Corpus of 5,000 anime (`animeID`, `name`, `score`, `genre`, `synopsis`) |
| `render.yaml` | One-click Render Blueprint deployment config |

---

## Evaluation & Ablation

Results from `evaluation_summary.csv` and `ablation_results.csv` (reproducible with `evaluate.py` and `ablation.py`):

### Model Comparison

| Model | P@5 | P@10 | AP@10 | Title MRR@10 | Title Success@1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `tfidf_sklearn` | 0.66 | 0.69 | 0.553 | 0.258 | 0.180 |
| `lsa` | 0.76 | 0.71 | 0.620 | 0.107 | 0.057 |
| `tfidf` (own index) | 0.68 | 0.74 | 0.610 | 0.737 | 0.643 |
| `bm25` | 0.76 | 0.75 | 0.622 | 0.798 | 0.720 |
| **`bm25f` (default)** | **0.78** | **0.81** | **0.662** | **0.906** | **0.873** |

### Preprocessing Ablation (BM25F)

| Config | Vocab | Postings | Build (s) | P@10 | AP@10 | Title MRR@10 |
| :--- | ---: | ---: | :---: | :---: | :---: | :---: |
| `raw` | 28,349 | 339,246 | 0.84 | 0.68 | 0.550 | 0.908 |
| `stopwords` | 28,051 | 229,837 | 0.78 | 0.69 | 0.561 | 0.908 |
| `stemming` | 21,558 | 334,222 | 1.15 | 0.80 | 0.668 | 0.905 |
| `stem+stop` | 21,349 | 225,498 | 1.06 | 0.81 | 0.662 | 0.906 |
| `stem+stop+bigrams` | 100,969 | 349,936 | 1.61 | 0.82 | 0.674 | 0.910 |

---

## Screenshots

### Known-Item Search (`death note` — BM25F)
664 matching documents retrieved in 4.2 ms with the original series ranked first.
![Known-item title search for death note using BM25F](docs/images/known-item-bm25f.jpg)

### Phrase Query: `"time travel"` (TF-IDF vs. LSA)
The custom inverted index enforces positional adjacency (7 exact matches), whereas LSA ignores phrase syntax and scores plain text semantically.
![Phrase query time travel under TF-IDF](docs/images/phrase-tfidf.jpg)
![Phrase query time travel under LSA](docs/images/phrase-lsa.jpg)

### Field Filter: `genre:mecha giant robots` (BM25F vs. LSA)
BM25F applies `genre:mecha` as a hard filter and ranks the rest; LSA treats `genre:mecha` as plain text.
![Field filter query under BM25F](docs/images/field-filter-bm25f.jpg)
![Field filter query under LSA](docs/images/field-filter-lsa.jpg)

### Exclusion Query: `zombie -genre:comedy` (TF-IDF)
Comedy titles are filtered out, leaving 2 ranked documents.
![Exclusion query zombie minus genre comedy under TF-IDF](docs/images/exclusion-tfidf.jpg)

### Boolean Query: `(robot OR alien) AND NOT genre:comedy` (BM25F vs. TF-IDF)
Both models retrieve the exact same 106-document boolean set (3.5 ms under BM25F), ranked differently by their scoring functions.
![Boolean query under BM25F](docs/images/boolean-bm25f.jpg)
![Boolean query under TF-IDF](docs/images/boolean-tfidf.jpg)

---

## Setup (Local)

```bash
git clone https://github.com/KuroiAkuma19/Anime_Search_Engine.git
cd Anime_Search_Engine

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python app.py
```

Open `http://127.0.0.1:5001` in your browser.

*(Optional)* Rebuild `index.pkl` for the LSA model:
```bash
python search_engine.py
```

---

## Deployment (Render Free Tier)

This repo includes a [`render.yaml`](render.yaml) Blueprint configured for Render's free tier:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn app:app --workers 1 --timeout 120`
- **Health check:** `/health`

Push to GitHub, choose **New → Blueprint** on [Render](https://render.com), and connect the repository. To prevent free-tier idle sleep, point a free uptime monitor (e.g., [UptimeRobot](https://uptimerobot.com/) or [cron-job.org](https://cron-job.org/)) at `https://<your-app>.onrender.com/health` every 10 minutes.

---

[Read the full Technical Report (DOCX)](Anime_Search_Engine_Technical_Report.docx)

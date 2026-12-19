"""
evaluate.py  -  compares every retrieval model on the same two tests.

Test A - topical search (10 natural-language queries, genre-proxy relevance)
    metrics: P@5, P@10, AP@10
    AP@10 here is the STANDARD definition:  sum(P@i * rel_i) / min(R, 10)
    where R = number of relevant docs in the corpus (huge for genre queries, so
    the denominator is 10).  The previous version divided by the number of
    relevant docs *retrieved*, which flatters a list with only one hit.

Test B - known-item / title search (300 random titles used as the query)
    metrics: MRR@10 and Success@1  (relevant = a doc with exactly that title)
    This is where the fielded models (title x3) separate from the flat ones.

Models
    tfidf_sklearn : original sklearn TF-IDF (synopsis + genre x2, no title)
    lsa           : original sklearn LSA (150 dims)
    tfidf         : own inverted index, log-tf x idf, cosine        (flat)
    bm25          : own inverted index, Okapi BM25                  (flat)
    bm25f         : own inverted index, fielded BM25                (title/genre/synopsis)

Run:  python evaluate.py
"""
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from ir_engine import IRSearchEngine
from search_engine import AnimeSearchEngine

# NOTE: genres are checked against the CURRENT anime_clean.csv. 'Magic', 'Shoujo',
# 'School', 'Police' and 'Martial Arts' do not exist in it (it uses 'Mahou Shoujo');
# a query whose targets are all missing can never score, so it is fixed below.
# 'School'/'Police'/'Martial Arts' are left in their sets - harmless, the other genre still exists.
TEST_QUERIES = {
    "giant robots fighting an alien invasion": {"Mecha", "Sci-Fi"},
    "high school students falling in love": {"Romance", "School"},
    "detective solving a murder mystery": {"Mystery", "Police"},
    "ninjas battling for their village": {"Martial Arts", "Action"},
    "a magical girl protecting the city": {"Mahou Shoujo"},
    "pirates sailing for treasure": {"Adventure", "Action"},
    "psychological thriller with a dark twist": {"Psychological", "Thriller"},
    "cooking competition between rival chefs": {"Slice of Life", "Comedy"},
    "post apocalyptic survival against zombies": {"Horror", "Supernatural"},
    "sports team training for a championship": {"Sports"},
}


def genre_set(g):
    return {x.strip() for x in str(g).split(",") if x.strip()}


def precision_at(rels, k):
    return sum(rels[:k]) / k


def average_precision(rels, total_relevant, k=10):
    hits, score = 0, 0.0
    for i, r in enumerate(rels[:k], start=1):
        if r:
            hits += 1
            score += hits / i
    return score / min(total_relevant, k) if total_relevant else 0.0


def topical_eval(search_fn, corpus_genres):
    """search_fn(query, k) -> DataFrame with a 'genre' column, best first."""
    rows = []
    for query, targets in TEST_QUERIES.items():
        res = search_fn(query, 10)
        rels = [1 if genre_set(g) & targets else 0 for g in res["genre"]]
        rels += [0] * (10 - len(rels))
        total = sum(1 for s in corpus_genres if s & targets)
        rows.append({"query": query,
                     "P@5": precision_at(rels, 5),
                     "P@10": precision_at(rels, 10),
                     "AP@10": average_precision(rels, total)})
    return pd.DataFrame(rows)


def title_sample(data, n=300, seed=7):
    return data.sample(n=n, random_state=seed)["name"].tolist()


def known_item_eval(search_fn, titles):
    rr, s1 = [], []
    for title in titles:
        res = search_fn(title, 10)
        rank = next((i for i, n in enumerate(res["name"], 1) if n == title), None)
        rr.append(1 / rank if rank else 0.0)
        s1.append(1.0 if rank == 1 else 0.0)
    return float(np.mean(rr)), float(np.mean(s1))


def build_models():
    ir = IRSearchEngine.from_csv()
    legacy = AnimeSearchEngine.load()
    assert (legacy.data["name"].values == ir.data["name"].values).all(), \
        "index.pkl is out of sync with anime_clean.csv - run: python search_engine.py"
    return ir, {
        "tfidf_sklearn": lambda q, k: legacy.search(q, k, "tfidf"),
        "lsa": lambda q, k: legacy.search(q, k, "lsa"),
        "tfidf": lambda q, k: ir.search(q, k, "tfidf")[0],
        "bm25": lambda q, k: ir.search(q, k, "bm25")[0],
        "bm25f": lambda q, k: ir.search(q, k, "bm25f")[0],
    }


def main():
    print("Building indexes...")
    ir, models = build_models()
    corpus_genres = ir.data["genre"].apply(genre_set).tolist()
    titles = title_sample(ir.data)

    summary, details = [], []
    for name, fn in models.items():
        topical = topical_eval(fn, corpus_genres)
        mrr, s1 = known_item_eval(fn, titles)
        summary.append({"model": name,
                        "P@5": topical["P@5"].mean(),
                        "P@10": topical["P@10"].mean(),
                        "AP@10": topical["AP@10"].mean(),
                        "title MRR@10": mrr,
                        "title Success@1": s1})
        details.append(topical.assign(model=name))

    summary = pd.DataFrame(summary)
    detail = pd.concat(details)[["model", "query", "P@5", "P@10", "AP@10"]]

    print("\n=== Test A: topical queries (genre proxy) + Test B: known-item title search ===")
    print(summary.round(3).to_string(index=False))

    print("\n=== Per-query AP@10 ===")
    print(detail.pivot(index="query", columns="model", values="AP@10")
          [list(models)].round(2).to_string())

    summary.to_csv("evaluation_summary.csv", index=False)
    detail.to_csv("evaluation_detail.csv", index=False)
    print("\nSaved evaluation_summary.csv and evaluation_detail.csv")


if __name__ == "__main__":
    main()

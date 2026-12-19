"""
ir_engine.py  -  ties it together:

    query string --parse--> AST --evaluate on postings--> candidate doc set
                                 --score terms (BM25F/BM25/TF-IDF)--> ranking

Retrieval  = boolean / phrase / field constraints (hard filters, merge algorithms)
Ranking    = term-at-a-time score accumulation over postings
Tie-break  = MAL score (so `NOT zombie` alone still returns something sensible)
"""
import time
from collections import Counter

import pandas as pd

from inverted_index import InvertedIndex, difference, intersect, union
from preprocess import Preprocessor
from query_parser import describe, parse

MODELS = ("bm25f", "bm25", "tfidf")
DATA_PATH = "anime_clean.csv"


class IRSearchEngine:
    def __init__(self, df: pd.DataFrame, preprocessor: Preprocessor = None):
        self.data = df.reset_index(drop=True)
        self.pre = preprocessor or Preprocessor()
        t0 = time.perf_counter()
        self.index = InvertedIndex(self.pre).build(self.data)
        self.build_seconds = time.perf_counter() - t0

    @classmethod
    def from_csv(cls, path=DATA_PATH, preprocessor=None):
        df = pd.read_csv(path)
        df["genre"] = df["genre"].fillna("")
        df["synopsis"] = df["synopsis"].fillna("")
        return cls(df, preprocessor)

    # ------------------------------------------------------------ evaluation --
    def _eval(self, node):
        """AST node -> sorted list of matching doc ids, or None if the node is
        'ignorable' (e.g. it was only stopwords)."""
        kind = node[0]

        if kind == "term":
            _, field, text = node
            toks = self.pre.analyze(text, with_bigrams=False)
            if not toks:
                return None
            if len(toks) == 1:
                return list(self.index.docs_for(toks[0][0], field))
            return self._phrase(field, text)               # "sci-fi" -> phrase

        if kind == "phrase":
            return self._phrase(node[1], node[2])

        if kind == "not":
            inner = self._eval(node[1])
            return None if inner is None else difference(self.index.all_docs, inner)

        parts = [r for r in (self._eval(c) for c in node[1]) if r is not None]
        if not parts:
            return None
        if kind == "and":
            parts.sort(key=len)                            # smallest list first
            out = parts[0]
            for p in parts[1:]:
                out = intersect(out, p)
            return out
        out = parts[0]                                     # "or"
        for p in parts[1:]:
            out = union(out, p)
        return out

    def _phrase(self, field, text):
        toks = self.pre.analyze(text, with_bigrams=False)
        if not toks:
            return None
        base = toks[0][1]
        return self.index.phrase_docs(field, [(t, p - base) for t, p in toks])

    def _positive_terms(self, node, out):
        """Collect (field, term) pairs that should contribute to the score."""
        if node is None or node[0] == "not":
            return
        kind = node[0]
        if kind in ("term", "phrase"):
            for term in self.pre.terms(node[2], with_bigrams=None if kind == "term" else False):
                out.append((node[1], term))
        else:
            for child in node[1]:
                self._positive_terms(child, out)

    # ---------------------------------------------------------------- search --
    def search(self, query: str, top_k: int = 10, model: str = "bm25f"):
        """returns (DataFrame, info-dict)"""
        t0 = time.perf_counter()
        parsed = parse(query)
        notes = []

        items = parsed.top_level_items()
        if parsed.explicit:
            hard, soft = [parsed.root] if parsed.root else [], []
        else:
            hard = [i for i in items
                    if i[0] in ("phrase", "not") or (i[0] == "term" and i[1] is not None)]
            soft = [i for i in items if i not in hard]

        # 1) retrieval: intersect all hard constraints
        candidates = None
        for node in hard:
            r = self._eval(node)
            if r is None:
                notes.append(f"ignored '{describe(node)}' (only stopwords)")
                continue
            candidates = r if candidates is None else intersect(candidates, r)

        # 2) ranking: score every positive term over its postings
        pairs = []
        for node in hard + soft:
            self._positive_terms(node, pairs)
        qtf = Counter(pairs)
        scores = {}
        for (field, term), n in qtf.items():
            for d, s in self.index.score_term(term, field, model, qtf=n).items():
                scores[d] = scores.get(d, 0.0) + s

        # docs to rank: must satisfy every hard constraint AND (if the query has
        # any scoring terms) contain at least one of them. A query made only of
        # exclusions (e.g. `NOT zombie`) has no scoring terms -> all candidates.
        if scores:
            docs = list(scores) if candidates is None else [d for d in candidates if d in scores]
        else:
            docs = candidates or []
        if not docs:
            notes.append("no documents matched")

        mal = self.data["score"].fillna(0).to_numpy()
        ranked = sorted(docs, key=lambda d: (-scores.get(d, 0.0), -mal[d]))
        if top_k is not None and top_k > 0:
            ranked = ranked[:top_k]

        out = self.data.iloc[ranked][["animeID", "name", "genre", "score"]].copy()
        out["similarity"] = [scores.get(d, 0.0) for d in ranked]
        out = out.reset_index(drop=True)

        if parsed.explicit:
            shown = describe(parsed.root)
        else:
            must = " , ".join(describe(n) for n in hard)
            rank = " ".join(describe(n) for n in soft)
            shown = " | ".join(x for x in (f"rank by: {rank}" if rank else "",
                                           f"must: {must}" if must else "") if x) or "(empty)"

        info = {
            "mode": parsed.mode,
            "parsed": shown,
            "n_matches": len(docs),
            "time_ms": (time.perf_counter() - t0) * 1000,
            "notes": notes,
            "model": model,
        }
        return out, info

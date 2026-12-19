"""
inverted_index.py  -  a from-scratch, positional, multi-field inverted index.

    index[field][term] -> PostingList(doc_ids=[...sorted...],
                                      tfs=[...],
                                      positions=[[p1, p2, ...], ...])

Three fields are indexed separately: title, genre, synopsis.

Contains
  * postings merge algorithms (intersect / union / difference)  -> boolean retrieval
  * positional phrase matching                                   -> "phrase queries"
  * three ranking models scored by walking postings (term-at-a-time):
        tfidf  : log-tf x idf, cosine-normalised, on the flat (all fields) text
        bm25   : Okapi BM25 on the flat text
        bm25f  : fielded BM25 (title x3, genre x2, synopsis x1)
"""
import math
from bisect import bisect_left
from collections import defaultdict

FIELDS = ("title", "genre", "synopsis")

# BM25F: per-field weight and per-field length-normalisation strength
FIELD_WEIGHTS = {"title": 3.0, "genre": 2.0, "synopsis": 1.0}
FIELD_B = {"title": 0.5, "genre": 0.3, "synopsis": 0.75}

# Flat (single-blob) models: genre counted twice, mirroring the original
# document = synopsis + genre + genre construction in search_engine.py
FLAT_WEIGHTS = {"title": 1.0, "genre": 2.0, "synopsis": 1.0}

K1 = 1.2
B_FLAT = 0.75


# ------------------------------------------------------------------ merges ---
def intersect(a, b):
    """AND: two-pointer merge of two sorted doc-id lists, O(|a|+|b|)."""
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            out.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return out


def union(a, b):
    """OR: merge keeping each doc once."""
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            out.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            out.append(a[i]); i += 1
        else:
            out.append(b[j]); j += 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out


def difference(a, b):
    """a AND NOT b."""
    i = j = 0
    out = []
    while i < len(a):
        if j >= len(b) or a[i] < b[j]:
            out.append(a[i]); i += 1
        elif a[i] == b[j]:
            i += 1; j += 1
        else:
            j += 1
    return out


class PostingList:
    __slots__ = ("doc_ids", "tfs", "positions")

    def __init__(self):
        self.doc_ids = []
        self.tfs = []
        self.positions = []


# ------------------------------------------------------------------- index ---
class InvertedIndex:
    def __init__(self, preprocessor):
        self.pre = preprocessor
        self.index = {f: {} for f in FIELDS}
        self.n_docs = 0

    # ---- build -------------------------------------------------------------
    def build(self, df):
        """df needs columns: name, genre, synopsis (row number == doc id)."""
        self.n_docs = len(df)
        self.field_len = {f: [0] * self.n_docs for f in FIELDS}
        columns = {"title": "name", "genre": "genre", "synopsis": "synopsis"}

        for doc_id, row in enumerate(df.to_dict("records")):
            for field in FIELDS:
                tokens = self.pre.analyze(row[columns[field]])
                self.field_len[field][doc_id] = len(tokens)
                positions = defaultdict(list)
                for term, pos in tokens:
                    positions[term].append(pos)
                postings = self.index[field]
                for term, plist in positions.items():
                    pl = postings.get(term)
                    if pl is None:
                        pl = postings[term] = PostingList()
                    pl.doc_ids.append(doc_id)        # docs visited in id order -> sorted
                    pl.tfs.append(len(plist))
                    pl.positions.append(plist)
        self._finalize()
        return self

    def _finalize(self):
        n = self.n_docs
        self.all_docs = list(range(n))
        self.avg_len = {f: (sum(l) / n or 1.0) for f, l in self.field_len.items()}

        self.flat_len = [sum(FLAT_WEIGHTS[f] * self.field_len[f][d] for f in FIELDS)
                         for d in range(n)]
        self.flat_avg = sum(self.flat_len) / n or 1.0

        # term -> sorted doc ids containing it in ANY field
        tmp = defaultdict(set)
        for f in FIELDS:
            for term, pl in self.index[f].items():
                tmp[term].update(pl.doc_ids)
        self.any_docs = {t: sorted(s) for t, s in tmp.items()}

        # document norms for cosine TF-IDF
        norms = [0.0] * n
        for term, docs in self.any_docs.items():
            idf = self._tfidf_idf(len(docs))
            for d, tf in self._flat_tf(term, FIELDS).items():
                w = (1 + math.log(tf)) * idf
                norms[d] += w * w
        self.tfidf_norm = [math.sqrt(x) or 1.0 for x in norms]

    # ---- accessors ---------------------------------------------------------
    def docs_for(self, term, field=None):
        if field is None:
            return self.any_docs.get(term, [])
        pl = self.index[field].get(term)
        return pl.doc_ids if pl else []

    def df(self, term, field=None):
        return len(self.docs_for(term, field))

    def stats(self):
        return {
            "docs": self.n_docs,
            "vocab_any_field": len(self.any_docs),
            "vocab_per_field": {f: len(self.index[f]) for f in FIELDS},
            "postings": sum(len(pl.doc_ids) for f in FIELDS for pl in self.index[f].values()),
            "positions": sum(len(p) for f in FIELDS for pl in self.index[f].values()
                             for p in pl.positions),
        }

    # ---- phrase matching (positional) --------------------------------------
    def phrase_docs(self, field, offset_terms):
        """
        offset_terms: [(term, offset_from_first_term), ...]
        A doc matches if, inside ONE field, term_i occurs at p + offset_i for some p.
        """
        fields = FIELDS if field is None else (field,)
        result = []
        for f in fields:
            plists = [self.index[f].get(t) for t, _ in offset_terms]
            if any(pl is None for pl in plists):
                continue
            cand = plists[0].doc_ids
            for pl in plists[1:]:
                cand = intersect(cand, pl.doc_ids)
            hits = []
            for d in cand:
                pos = [pl.positions[bisect_left(pl.doc_ids, d)] for pl in plists]
                rest = [set(p) for p in pos[1:]]
                offs = [o for _, o in offset_terms[1:]]
                if any(all((p0 + o) in r for r, o in zip(rest, offs)) for p0 in pos[0]):
                    hits.append(d)
            result = union(result, hits)
        return result

    # ---- ranking -----------------------------------------------------------
    @staticmethod
    def _bm25_idf(df, n):
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def _tfidf_idf(self, df):
        return math.log((1 + self.n_docs) / (1 + df)) + 1      # smooth idf (as sklearn)

    def _flat_tf(self, term, fields):
        acc = defaultdict(float)
        for f in fields:
            pl = self.index[f].get(term)
            if pl:
                w = FLAT_WEIGHTS[f]
                for d, tf in zip(pl.doc_ids, pl.tfs):
                    acc[d] += w * tf
        return acc

    def score_term(self, term, field, model, qtf=1):
        """One query term's contribution to every doc that contains it -> {doc: score}.
        field=None searches all fields; field='title' etc. restricts to that field."""
        fields = FIELDS if field is None else (field,)
        df = self.df(term, field)
        if df == 0:
            return {}

        if model == "bm25f":
            acc = defaultdict(float)
            for f in fields:
                pl = self.index[f].get(term)
                if not pl:
                    continue
                w, b, avg, lens = FIELD_WEIGHTS[f], FIELD_B[f], self.avg_len[f], self.field_len[f]
                for d, tf in zip(pl.doc_ids, pl.tfs):
                    acc[d] += w * tf / (1 - b + b * lens[d] / avg)   # length-normalised tf
            idf = self._bm25_idf(df, self.n_docs)
            return {d: idf * v / (K1 + v) for d, v in acc.items()}    # saturation

        tfs = self._flat_tf(term, fields)
        if field is None:
            lens, avg = self.flat_len, self.flat_avg
        else:
            lens, avg = self.field_len[field], self.avg_len[field]

        if model == "bm25":
            idf = self._bm25_idf(df, self.n_docs)
            return {d: idf * tf * (K1 + 1) / (tf + K1 * (1 - B_FLAT + B_FLAT * lens[d] / avg))
                    for d, tf in tfs.items()}

        if model == "tfidf":
            idf = self._tfidf_idf(df)
            qw = (1 + math.log(qtf)) * idf
            return {d: qw * (1 + math.log(tf)) * idf / self.tfidf_norm[d]
                    for d, tf in tfs.items()}

        raise ValueError(f"unknown model {model!r}")

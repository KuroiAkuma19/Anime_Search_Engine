"""
preprocess.py  -  text analysis pipeline (tokenise -> stopwords -> stem -> bigrams)

Every stage can be switched off, which is what makes the ablation study
(ablation.py) possible: same corpus, same ranking model, only the analysis
chain changes.

analyze() returns (term, position) pairs. Positions are positions in the RAW
token stream, i.e. stopwords are removed but still "occupy" a slot. That is
what lets a phrase query like "time of eve" demand real adjacency.
"""
import re
import unicodedata

from nltk.stem import PorterStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_TAG_RE = re.compile(r"<[^>]+>")
_POSSESSIVE_RE = re.compile(r"(?<=\w)'s\b")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


class Preprocessor:
    def __init__(self, stem: bool = True, stopwords: bool = True, bigrams: bool = False):
        self.stem = stem
        self.stopwords = stopwords
        self.bigrams = bigrams
        self._stemmer = PorterStemmer() if stem else None
        self._stem_cache = {}

    # --- keep the pickle small / version-proof: never pickle the stemmer -----
    def __getstate__(self):
        state = self.__dict__.copy()
        state["_stemmer"] = None
        state["_stem_cache"] = {}
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        self._stemmer = PorterStemmer() if self.stem else None

    def label(self) -> str:
        parts = ["stem" if self.stem else "no-stem",
                 "stop" if self.stopwords else "no-stop"]
        if self.bigrams:
            parts.append("bigrams")
        return "+".join(parts)

    # ------------------------------------------------------------------------
    @staticmethod
    def normalize(text) -> str:
        """Unicode/punctuation normalisation shared by index time and query time."""
        text = str(text).replace("\u2019", "'").replace("\u2018", "'")
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        text = text.lower()
        text = _TAG_RE.sub(" ", text)
        text = _POSSESSIVE_RE.sub("", text)      # journey's -> journey
        return text.replace("'", "")             # don't -> dont

    def _stem_word(self, word: str) -> str:
        if self._stemmer is None:
            return word
        cached = self._stem_cache.get(word)
        if cached is None:
            cached = self._stem_cache[word] = self._stemmer.stem(word)
        return cached

    def analyze(self, text, with_bigrams: bool = None):
        """text -> [(term, position), ...]"""
        use_bigrams = self.bigrams if with_bigrams is None else with_bigrams
        raw = _TOKEN_RE.findall(self.normalize(text))

        kept = []
        for pos, tok in enumerate(raw):
            if self.stopwords and tok in ENGLISH_STOP_WORDS:
                continue
            if len(tok) == 1 and not tok.isdigit():
                continue
            kept.append((self._stem_word(tok), pos))

        if use_bigrams:
            extra = [(f"{a}_{b}", pa)
                     for (a, pa), (b, pb) in zip(kept, kept[1:]) if pb == pa + 1]
            kept = sorted(kept + extra, key=lambda x: x[1])
        return kept

    def terms(self, text, with_bigrams: bool = None):
        return [t for t, _ in self.analyze(text, with_bigrams)]

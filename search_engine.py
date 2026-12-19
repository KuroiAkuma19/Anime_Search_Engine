import re
import pickle
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = "anime_clean.csv"
INDEX_PATH = "index.pkl"
LSA_DIMENSIONS = 150

def clean_text(text: str) -> str:
    text = str(text).lower()
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def load_data(path: str = DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["genre"] = df["genre"].fillna("")
    df["synopsis"] = df["synopsis"].fillna("")
    
    df["document"] = (
        df["synopsis"].apply(clean_text) + " " +
        (df["genre"].apply(clean_text) + " ") * 2
    )
    return df.reset_index(drop=True)

class AnimeSearchEngine:
    def __init__(self, data: pd.DataFrame):
        self.data = data
        self.documents = data["document"].tolist()

        self.tfidf = TfidfVectorizer(
            max_df=0.85, 
            min_df=2, 
            stop_words="english", 
            sublinear_tf=True
        )
        self.tfidf_matrix = self.tfidf.fit_transform(self.documents)

        self.svd = TruncatedSVD(n_components=LSA_DIMENSIONS, random_state=42)
        self.lsa_matrix = self.svd.fit_transform(self.tfidf_matrix)
        
        norms = np.linalg.norm(self.lsa_matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1
        self.normalized_lsa_matrix = self.lsa_matrix / norms

    def search(self, query: str, top_k: int = 10, method: str = "tfidf") -> pd.DataFrame:
        clean_query = clean_text(query)
        query_vector = self.tfidf.transform([clean_query])

        if method == "tfidf":
            scores = cosine_similarity(query_vector, self.tfidf_matrix).flatten()
        elif method == "lsa":
            lsa_query = self.svd.transform(query_vector)
            lsa_query = lsa_query / (np.linalg.norm(lsa_query) or 1)
            scores = (self.normalized_lsa_matrix @ lsa_query.T).flatten()
        else:
            raise ValueError("Method must be 'tfidf' or 'lsa'")

        top_indices = np.argsort(scores)[::-1]
        if top_k is not None and top_k > 0:
            top_indices = top_indices[:top_k]
        results = self.data.iloc[top_indices][["animeID", "name", "genre", "score"]].copy()
        results["similarity"] = scores[top_indices]
        return results.reset_index(drop=True)

    def save(self, path: str = INDEX_PATH):
        with open(path, "wb") as file:
            pickle.dump(self, file)

    @staticmethod
    def load(path: str = INDEX_PATH) -> "AnimeSearchEngine":
        # index.pkl is written while this file runs as __main__, so the pickle refers
        # to "__main__.AnimeSearchEngine". Redirect it to this module so loading also
        # works from app.py under gunicorn / flask run / tests.
        class _Unpickler(pickle.Unpickler):
            def find_class(self, module, name):
                if name == "AnimeSearchEngine":
                    return AnimeSearchEngine
                return super().find_class(module, name)

        with open(path, "rb") as file:
            return _Unpickler(file).load()

if __name__ == "__main__":
    print("Loading data...")
    df = load_data()
    print(f"{len(df)} anime loaded. Building search index...")

    engine = AnimeSearchEngine(df)
    engine.save()
    print("Index saved successfully!")

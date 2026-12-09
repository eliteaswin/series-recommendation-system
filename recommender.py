"""TF-IDF + cosine-similarity recommendation engine."""

import difflib
import re
from pathlib import Path

import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATASET = BASE_DIR / "dataset" / "tv_series.csv"

REQUIRED_COLUMNS = ["name", "genres", "year", "rating", "summary", "poster"]


def split_genres(value):
    """Turn 'Drama|Crime' into ['Drama', 'Crime']."""
    if not isinstance(value, str):
        return []
    return [part.strip() for part in value.split("|") if part.strip()]


class SeriesRecommender:
    def __init__(self, csv_path=DEFAULT_DATASET):
        self.df = self._load_data(csv_path)
        self.genres = self._collect_genres()
        self._build_model()

    # ------------------------------------------------------------------ data
    def _load_data(self, csv_path):
        path = Path(csv_path)
        if not path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {path}\n"
                "Run 'python build_dataset.py' to create it."
            )

        df = pd.read_csv(path)

        # Make sure the app still works if a column is missing.
        for column in REQUIRED_COLUMNS:
            if column not in df.columns:
                df[column] = ""
        if "id" not in df.columns:
            df["id"] = range(1, len(df) + 1)

        # Clean text columns and handle missing values.
        df["name"] = df["name"].fillna("").astype(str).str.strip()
        df = df[df["name"] != ""]
        df["genres"] = df["genres"].fillna("").astype(str)
        df["summary"] = df["summary"].fillna("").astype(str)
        df["poster"] = df["poster"].fillna("").astype(str)

        # Duplicates: by id first, then by case-insensitive title.
        df = df.drop_duplicates(subset=["id"], keep="first")
        df["_name_key"] = df["name"].str.lower()
        df = df.drop_duplicates(subset=["_name_key"], keep="first")

        # Numeric columns; invalid values become NaN and are shown as missing.
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
        df["genre_list"] = df["genres"].apply(split_genres)

        return df.reset_index(drop=True)

    def _collect_genres(self):
        found = {}
        for genres in self.df["genre_list"]:
            for genre in genres:
                found.setdefault(genre.lower(), genre)
        return sorted(found.values(), key=str.lower)

    # ----------------------------------------------------------------- model
    def _build_model(self):
        """Create TF-IDF vectors from genres and descriptions.

        Series share genres more often than exact plot words, so the genre
        vector gets extra weight. The description adds finer similarity.
        """
        genre_text = self.df["genres"].str.replace("|", " ", regex=False)

        genre_vectorizer = TfidfVectorizer(
            stop_words="english",
            sublinear_tf=True,
        )
        description_vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.5,
            sublinear_tf=True,
        )

        genre_matrix = genre_vectorizer.fit_transform(genre_text)
        description_matrix = description_vectorizer.fit_transform(
            self.df["summary"]
        )

        self.vectorizer = (genre_vectorizer, description_vectorizer)
        self.tfidf_matrix = hstack(
            [genre_matrix * 2, description_matrix]
        ).tocsr()

    # -------------------------------------------------------------- lookups
    def _find_index(self, query):
        key = re.sub(r"\s+", " ", query.lower()).strip()
        if not key:
            return None

        names = self.df["_name_key"]

        # 1. Exact title match.
        exact = self.df.index[names == key]
        if len(exact):
            return int(exact[0])

        # 2. Partial match: pick the closest title.
        partial = self.df.index[names.str.contains(re.escape(key), regex=True)]
        if len(partial):
            return int(
                max(
                    partial,
                    key=lambda index: (
                        difflib.SequenceMatcher(None, key, names[index]).ratio(),
                        self._rating(index),
                    ),
                )
            )

        # 3. Typo-tolerant fuzzy match.
        close = difflib.get_close_matches(key, names.tolist(), n=1, cutoff=0.55)
        if close:
            return int(names[names == close[0]].index[0])

        return None

    def _rating(self, index):
        value = self.df.at[index, "rating"]
        return float(value) if pd.notna(value) else 0.0

    def _record(self, index):
        row = self.df.iloc[index]
        rating = round(float(row["rating"]), 1) if pd.notna(row["rating"]) else None
        year = int(row["year"]) if pd.notna(row["year"]) else None
        return {
            "id": int(row["id"]) if pd.notna(row["id"]) else index,
            "name": row["name"],
            "genres": row["genre_list"],
            "year": year,
            "rating": rating,
            "summary": row["summary"],
            "poster": row["poster"],
        }

    # --------------------------------------------------------------- public
    def search(self, query):
        """Return (index, series) for the best title match, or None."""
        index = self._find_index(query)
        if index is None:
            return None
        return index, self._record(index)

    def recommend(self, index, limit=5):
        """Return the most similar series using cosine similarity."""
        scores = cosine_similarity(
            self.tfidf_matrix[index], self.tfidf_matrix
        ).flatten()
        order = scores.argsort()[::-1]

        results = []
        for other in order:
            if int(other) == index:
                continue
            results.append(self._record(int(other)))
            if len(results) == limit:
                break
        return results

    def recommend_by_genre(self, genre, limit=5):
        """Return (canonical genre, top-rated series) or None if unknown."""
        wanted = genre.strip().lower()
        canonical = next((g for g in self.genres if g.lower() == wanted), None)
        if canonical is None:
            return None

        mask = self.df["genre_list"].apply(
            lambda items: any(item.lower() == wanted for item in items)
        )
        subset = self.df[mask].sort_values(
            ["rating", "year"], ascending=[False, False], na_position="last"
        )
        return canonical, [self._record(i) for i in subset.index[:limit]]

    def top_rated(self, limit=6):
        """Top-rated series, used for the landing page."""
        subset = self.df[self.df["rating"].notna()].sort_values(
            ["rating", "year"], ascending=[False, False]
        )
        return [self._record(i) for i in subset.index[:limit]]

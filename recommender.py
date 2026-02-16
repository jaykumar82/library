import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel


class ContentBasedRecommender:
    def __init__(self):
        self.tfidf = TfidfVectorizer(stop_words='english')
        self.tfidf_matrix = None
        self.df = None
        self.indices = None
        self.user_ratings = None

    def fit(self, df, id_col='id', features=None, user_ratings=None):
        if features is None:
            features = ['title', 'author', 'genre', 'description']
        df = df.copy()
        df[features] = df[features].fillna('')
        df['content'] = df[features].agg(' '.join, axis=1)
        
        df['genre'] = df['genre'].fillna('')
        df['author'] = df['author'].fillna('')
        self.df = df.reset_index(drop=True)
        self.tfidf_matrix = self.tfidf.fit_transform(self.df['content'])
        self.indices = pd.Series(self.df.index, index=self.df[id_col].astype(str)).drop_duplicates()
        if user_ratings is not None:
            self.set_user_ratings(user_ratings)

    def set_user_ratings(self, user_ratings):
        required = {'user_id', 'book_id', 'rating'}
        if not required.issubset(set(user_ratings.columns)):
            raise ValueError("user_ratings must contain columns: 'user_id','book_id','rating'")
        self.user_ratings = user_ratings.copy()

    def _get_index(self, book_id_or_title):
        bid = str(book_id_or_title)
        if bid in self.indices:
            return int(self.indices[bid])
        matches = self.df[self.df['title'].str.lower() == str(book_id_or_title).lower()]
        if not matches.empty:
            return int(matches.index[0])
        raise ValueError(f'Book id/title not found: {book_id_or_title}')

    def user_profile(self, user_id, rating_threshold=4):
        if self.user_ratings is None:
            return {'favorite_genres': set(), 'favorite_authors': set()}
        ur = self.user_ratings[self.user_ratings['user_id'] == user_id]
        ur = ur[ur['rating'] >= rating_threshold]
        if ur.empty:
            return {'favorite_genres': set(), 'favorite_authors': set()}
        rated_books = self.df[self.df['id'].astype(str).isin(ur['book_id'].astype(str))]
        fav_genres = set(rated_books['genre'].dropna().unique())
        fav_authors = set(rated_books['author'].dropna().unique())
        return {'favorite_genres': fav_genres, 'favorite_authors': fav_authors}

    def recommend(self, book_id, topn=5):
        """Generic content-based recommendation (unchanged behavior)."""
        idx = self._get_index(book_id)
        cosine_similarities = linear_kernel(self.tfidf_matrix[idx:idx+1], self.tfidf_matrix).flatten()
        related_docs_indices = cosine_similarities.argsort()[::-1]
        related_docs_indices = [i for i in related_docs_indices if i != idx][:topn]
        results = self.df.iloc[related_docs_indices].copy()
        results['score'] = cosine_similarities[related_docs_indices]
        return results[['id', 'title', 'author', 'genre', 'score']]

    def recommend_by_genre(self, book_id_or_title, topn=5, user_id=None, user_boost=0.2, author_boost=0.05):
        """Recommend books from the same genre as the provided book/title.

        If user_id is provided and ratings exist, boost books that match user's favorite genres/authors.
        """
        idx = self._get_index(book_id_or_title)
        target_genre = self.df.at[idx, 'genre']
        candidates = self.df[self.df['genre'] == target_genre].index.tolist()
        if idx in candidates:
            candidates.remove(idx)
        if not candidates:
            return self.recommend(book_id_or_title, topn=topn)
        cosine_similarities = linear_kernel(self.tfidf_matrix[idx:idx+1], self.tfidf_matrix).flatten()
        scores = []
        profile = self.user_profile(user_id) if user_id is not None else {'favorite_genres': set(), 'favorite_authors': set()}
        for i in candidates:
            score = float(cosine_similarities[i])
            
            if self.df.at[i, 'genre'] in profile['favorite_genres']:
                score += user_boost
            
            if self.df.at[i, 'author'] in profile['favorite_authors']:
                score += author_boost
            scores.append((i, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        top = scores[:topn]
        indices = [i for i, s in top]
        results = self.df.loc[indices].copy()
        results['score'] = [s for i, s in top]
        return results[['id', 'title', 'author', 'genre', 'score']]

    def recommend_by_author(self, book_id_or_title, topn=5, user_id=None, user_boost=0.15, genre_boost=0.05):
        """Recommend books by the same author as the provided book/title.

        If user_id is provided and ratings exist, boost books that match user's favorite authors/genres.
        """
        idx = self._get_index(book_id_or_title)
        target_author = self.df.at[idx, 'author']
        candidates = self.df[self.df['author'] == target_author].index.tolist()
        if idx in candidates:
            candidates.remove(idx)
        if not candidates:
            return self.recommend(book_id_or_title, topn=topn)
        cosine_similarities = linear_kernel(self.tfidf_matrix[idx:idx+1], self.tfidf_matrix).flatten()
        scores = []
        profile = self.user_profile(user_id) if user_id is not None else {'favorite_genres': set(), 'favorite_authors': set()}
        for i in candidates:
            score = float(cosine_similarities[i])
            if self.df.at[i, 'author'] in profile['favorite_authors']:
                score += user_boost
            if self.df.at[i, 'genre'] in profile['favorite_genres']:
                score += genre_boost
            scores.append((i, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        top = scores[:topn]
        indices = [i for i, s in top]
        results = self.df.loc[indices].copy()
        results['score'] = [s for i, s in top]
        return results[['id', 'title', 'author', 'genre', 'score']]

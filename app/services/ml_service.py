"""
Machine Learning service for book recommendations
"""
import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from typing import List, Tuple, Optional
from dotenv import load_dotenv

load_dotenv()


class MLRecommendationService:
    """Service for ML-based book recommendations"""
    
    def __init__(self):
        """Initialize ML service"""
        self.model_path = os.getenv("RECOMMENDATION_MODEL_PATH", "./ml_models/book_recommender.pkl")
        self.scaler_path = os.getenv("SCALER_PATH", "./ml_models/scaler.pkl")
        
        self.model: Optional[RandomForestClassifier] = None
        self.scaler: Optional[StandardScaler] = None
        self.genre_encoder: Optional[LabelEncoder] = None
        
        self._load_models()
    
    def _load_models(self):
        """Load trained models from disk"""
        try:
            if os.path.exists(self.model_path):
                with open(self.model_path, 'rb') as f:
                    model_data = pickle.load(f)
                    self.model = model_data.get('model')
                    self.genre_encoder = model_data.get('genre_encoder')
                print("ML model loaded successfully")
            else:
                print(f"Model file not found at {self.model_path}")
                print("Please train the model first using the training script.")
            
            if os.path.exists(self.scaler_path):
                with open(self.scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                print("Scaler loaded successfully")
        
        except Exception as e:
            print(f"Error loading models: {e}")
    
    def save_models(self):
        """Save trained models to disk"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            
            model_data = {
                'model': self.model,
                'genre_encoder': self.genre_encoder
            }
            
            with open(self.model_path, 'wb') as f:
                pickle.dump(model_data, f)
            
            if self.scaler:
                with open(self.scaler_path, 'wb') as f:
                    pickle.dump(self.scaler, f)
            
            print("Models saved successfully")
        
        except Exception as e:
            print(f"Error saving models: {e}")
    
    def train_model(self, books_data: pd.DataFrame):
        """
        Train the recommendation model
        
        Args:
            books_data: DataFrame with columns: genre, year_published, avg_rating, review_count
        """
        try:
            # Prepare features
            self.genre_encoder = LabelEncoder()
            books_data['genre_encoded'] = self.genre_encoder.fit_transform(books_data['genre'])
            
            X = books_data[['genre_encoded', 'year_published', 'avg_rating', 'review_count']].values
            
            # Create target variable (books with rating >= 4.0 are recommended)
            y = (books_data['avg_rating'] >= 4.0).astype(int).values
            
            # Scale features
            self.scaler = StandardScaler()
            X_scaled = self.scaler.fit_transform(X)
            
            # Train model
            self.model = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            self.model.fit(X_scaled, y)
            
            # Save models
            self.save_models()
            
            print("Model training completed successfully")
            
        except Exception as e:
            print(f"Error training model: {e}")
            raise
    
    def predict_recommendation_score(
        self,
        genre: str,
        year_published: int,
        avg_rating: float,
        review_count: int
    ) -> float:
        """
        Predict recommendation score for a book
        
        Args:
            genre: Book genre
            year_published: Year of publication
            avg_rating: Average rating
            review_count: Number of reviews
            
        Returns:
            float: Recommendation score (0-1)
        """
        if self.model is None or self.scaler is None or self.genre_encoder is None:
            # Fallback to simple scoring if model not available
            return self._simple_score(avg_rating, review_count)
        
        try:
            # Encode genre
            try:
                if hasattr(self.genre_encoder, 'classes_'):
                    genre_encoded = self.genre_encoder.transform([genre])[0]  # type: ignore
                else:
                    genre_encoded = 0
            except (ValueError, AttributeError):
                # Use most common genre as fallback
                genre_encoded = 0
            
            # Prepare features
            features = np.array([[genre_encoded, year_published, avg_rating, review_count]])
            features_scaled = self.scaler.transform(features)
            
            # Predict probability
            score = self.model.predict_proba(features_scaled)[0][1]
            
            return float(score)
        
        except Exception as e:
            print(f"Error predicting score: {e}")
            return self._simple_score(avg_rating, review_count)
    
    def _simple_score(self, avg_rating: float, review_count: int) -> float:
        """
        Simple scoring function as fallback
        
        Args:
            avg_rating: Average rating
            review_count: Number of reviews
            
        Returns:
            float: Simple score
        """
        # Normalize rating (0-5 to 0-1)
        rating_score = avg_rating / 5.0
        
        # Normalize review count (log scale)
        review_score = min(np.log1p(review_count) / 10.0, 1.0)
        
        # Weighted combination
        return 0.7 * rating_score + 0.3 * review_score
    
    def get_recommendations(
        self,
        books: List[dict],
        genre_filter: Optional[str] = None,
        min_rating: Optional[float] = None,
        limit: int = 5
    ) -> List[Tuple[dict, float]]:
        """
        Get book recommendations
        
        Args:
            books: List of book dictionaries
            genre_filter: Optional genre filter
            min_rating: Optional minimum rating filter
            limit: Maximum number of recommendations
            
        Returns:
            List of tuples (book, score)
        """
        recommendations = []
        
        for book in books:
            # Apply filters
            if genre_filter and book.get('genre') != genre_filter:
                continue
            
            avg_rating = book.get('avg_rating', 0.0)
            if min_rating and avg_rating < min_rating:
                continue
            
            # Calculate score
            score = self.predict_recommendation_score(
                genre=book.get('genre', 'Unknown'),
                year_published=book.get('year_published', 2000),
                avg_rating=avg_rating,
                review_count=book.get('review_count', 0)
            )
            
            recommendations.append((book, score))
        
        # Sort by score and return top N
        recommendations.sort(key=lambda x: x[1], reverse=True)
        return recommendations[:limit]


# Singleton instance
ml_service = MLRecommendationService()



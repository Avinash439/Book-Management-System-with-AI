"""
Script to train the ML recommendation model
"""
import sys
import os
import pandas as pd
import numpy as np

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.ml_service import ml_service


def generate_sample_data(n_samples=1000):
    """
    Generate sample book data for training
    
    Args:
        n_samples: Number of samples to generate
        
    Returns:
        pd.DataFrame: Sample book data
    """
    np.random.seed(42)
    
    genres = ['Fiction', 'Non-Fiction', 'Science Fiction', 'Mystery', 'Romance', 
              'Thriller', 'Fantasy', 'Biography', 'History', 'Self-Help']
    
    data = {
        'genre': np.random.choice(genres, n_samples),
        'year_published': np.random.randint(1950, 2024, n_samples),
        'avg_rating': np.random.uniform(2.0, 5.0, n_samples),
        'review_count': np.random.randint(0, 1000, n_samples)
    }
    
    df = pd.DataFrame(data)
    
    # Add some correlation: newer books with more reviews tend to have higher ratings
    df.loc[df['year_published'] > 2010, 'avg_rating'] += 0.3
    df.loc[df['review_count'] > 500, 'avg_rating'] += 0.2
    df['avg_rating'] = df['avg_rating'].clip(0, 5)
    
    return df


def main():
    """
    Main function to train the model
    """
    print("Generating sample training data...")
    training_data = generate_sample_data(n_samples=1000)
    
    print(f"Training data shape: {training_data.shape}")
    print("\nSample data:")
    print(training_data.head())
    
    print("\nTraining ML model...")
    ml_service.train_model(training_data)
    
    print("\nModel training completed!")
    print(f"Model saved to: {ml_service.model_path}")
    print(f"Scaler saved to: {ml_service.scaler_path}")
    
    # Test prediction
    print("\nTesting model prediction...")
    test_score = ml_service.predict_recommendation_score(
        genre='Fiction',
        year_published=2020,
        avg_rating=4.5,
        review_count=100
    )
    print(f"Test recommendation score: {test_score:.4f}")


if __name__ == "__main__":
    main()


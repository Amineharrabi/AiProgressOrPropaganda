"""
Feature extraction module for AI Hype Detection
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)

class FeatureExtractor:
    """
    Feature extraction utilities
    """
    
    def __init__(self):
        """Initialize feature extractor"""
        self.tfidf_vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        logger.info("Feature extractor initialized")
    
    def extract_temporal_features(self, df: pd.DataFrame, date_column: str) -> pd.DataFrame:
        """
        Extract temporal features from date column
        
        Args:
            df: DataFrame with date column
            date_column: Name of date column
            
        Returns:
            DataFrame with temporal features
        """
        if date_column not in df.columns:
            logger.error(f"Date column '{date_column}' not found")
            return df
        
        result_df = df.copy()
        
        # Convert to datetime
        result_df[date_column] = pd.to_datetime(result_df[date_column])
        
        # Extract temporal features
        result_df['year'] = result_df[date_column].dt.year
        result_df['month'] = result_df[date_column].dt.month
        result_df['day'] = result_df[date_column].dt.day
        result_df['day_of_week'] = result_df[date_column].dt.dayofweek
        result_df['week_of_year'] = result_df[date_column].dt.isocalendar().week
        result_df['quarter'] = result_df[date_column].dt.quarter
        result_df['is_weekend'] = result_df[date_column].dt.dayofweek >= 5
        result_df['is_business_day'] = result_df[date_column].dt.dayofweek < 5
        
        logger.info(f"Extracted temporal features from column: {date_column}")
        return result_df
    
    def extract_text_features(self, texts: List[str]) -> Dict[str, Any]:
        """
        Extract features from text data
        
        Args:
            texts: List of text strings
            
        Returns:
            Dictionary with text features
        """
        if not texts:
            return {}
        
        features = {
            'avg_length': np.mean([len(text) for text in texts]),
            'avg_words': np.mean([len(text.split()) for text in texts]),
            'total_texts': len(texts),
            'min_length': min([len(text) for text in texts]),
            'max_length': max([len(text) for text in texts])
        }
        
        return features
    
    def extract_numeric_features(self, data: np.ndarray) -> Dict[str, float]:
        """
        Extract statistical features from numeric data
        
        Args:
            data: Numeric data array
            
        Returns:
            Dictionary with statistical features
        """
        if len(data) == 0:
            return {}
        
        return {
            'mean': float(np.mean(data)),
            'std': float(np.std(data)),
            'min': float(np.min(data)),
            'max': float(np.max(data)),
            'median': float(np.median(data)),
            'range': float(np.max(data) - np.min(data)),
            'variance': float(np.var(data)),
            'skewness': float(stats.skew(data)) if len(data) > 2 else 0.0,
            'kurtosis': float(stats.kurtosis(data)) if len(data) > 3 else 0.0,
            'q25': float(np.percentile(data, 25)),
            'q75': float(np.percentile(data, 75)),
            'iqr': float(np.percentile(data, 75) - np.percentile(data, 25))
        }
    
    def create_features_dataframe(self, features_dict: Dict[str, Any]) -> pd.DataFrame:
        """
        Create a DataFrame from features dictionary
        
        Args:
            features_dict: Dictionary of features
            
        Returns:
            DataFrame with features
        """
        # Flatten nested dictionaries
        flat_features = {}
        for key, value in features_dict.items():
            if isinstance(value, dict):
                for subkey, subvalue in value.items():
                    flat_features[f"{key}_{subkey}"] = subvalue
            else:
                flat_features[key] = value
        
        return pd.DataFrame([flat_features])
    
    def extract_engagement_features(self, df: pd.DataFrame, 
                                   engagement_columns: List[str]) -> pd.DataFrame:
        """
        Extract features from engagement metrics
        
        Args:
            df: DataFrame with engagement columns
            engagement_columns: List of engagement metric columns
            
        Returns:
            DataFrame with engagement features
        """
        result_df = df.copy()
        
        for col in engagement_columns:
            if col in result_df.columns:
                data = pd.to_numeric(result_df[col], errors='coerce')
                
                # Log transform for skewed data
                result_df[f'{col}_log'] = np.log1p(data)
                
                # Z-score normalized version
                result_df[f'{col}_zscore'] = (data - data.mean()) / data.std()
                
                # Percentile rank
                result_df[f'{col}_percentile'] = data.rank(pct=True)
        
        logger.info(f"Extracted engagement features from columns: {engagement_columns}")
        return result_df
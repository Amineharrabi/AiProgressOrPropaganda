"""
Sentiment analysis module for AI Hype Detection
"""

import logging
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

class VADERSentimentAnalyzer:
    """
    VADER sentiment analyzer wrapper for batch processing
    """
    
    def __init__(self):
        """Initialize VADER sentiment analyzer"""
        self.analyzer = SentimentIntensityAnalyzer()
        logger.info("VADER sentiment analyzer initialized")
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyze sentiment of a single text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with sentiment scores
        """
        if not text or pd.isna(text):
            return {
                'compound': 0.0,
                'positive': 0.0,
                'negative': 0.0,
                'neutral': 1.0,
                'confidence': 0.0
            }
        
        scores = self.analyzer.polarity_scores(text)
        
        return {
            'compound': scores['compound'],
            'positive': scores['pos'],
            'negative': scores['neg'], 
            'neutral': scores['neu'],
            'confidence': 1.0  # VADER doesn't provide confidence, so we assume max
        }
    
    def analyze_batch(self, texts: List[str]) -> List[Dict[str, float]]:
        """
        Analyze sentiment of multiple texts in batch
        
        Args:
            texts: List of texts to analyze
            
        Returns:
            List of sentiment analysis results
        """
        results = []
        
        for text in texts:
            result = self.analyze_sentiment(text)
            results.append(result)
        
        logger.info(f"Analyzed sentiment for {len(texts)} texts")
        return results

class SentimentAnalyzer:
    """
    Generic sentiment analyzer interface
    """

    def __init__(self, analyzer_type: str = "vader"):
        """
        Initialize sentiment analyzer

        Args:
            analyzer_type: Type of analyzer ('vader', 'textblob', etc.)
        """
        self.analyzer_type = analyzer_type

        if analyzer_type == "vader":
            self.analyzer = VADERSentimentAnalyzer()
        else:
            # Default to VADER for now
            self.analyzer = VADERSentimentAnalyzer()

        logger.info(f"Sentiment analyzer initialized with type: {analyzer_type}")

    def analyze_text(self, text: str) -> Dict[str, float]:
        """Analyze sentiment of a single text."""
        return self.analyzer.analyze_sentiment(text)

    def analyze_batch(self, texts: List[str]) -> List[Dict[str, float]]:
        """Analyze sentiment of multiple texts in batch."""
        return self.analyzer.analyze_batch(texts)

    def add_sentiment_to_dataframe(self, df: pd.DataFrame, text_column: str) -> pd.DataFrame:
        """
        Add sentiment analysis results to a DataFrame.

        Args:
            df: DataFrame to add sentiment to
            text_column: Column containing text to analyze

        Returns:
            DataFrame with added sentiment columns
        """
        if text_column not in df.columns:
            logger.error(f"Text column '{text_column}' not found in DataFrame")
            return df

        texts = df[text_column].fillna('').astype(str).tolist()
        sentiment_results = self.analyze_batch(texts)

        df = df.copy()
        df['sentiment_compound'] = [r['compound'] for r in sentiment_results]
        df['sentiment_positive'] = [r['positive'] for r in sentiment_results]
        df['sentiment_negative'] = [r['negative'] for r in sentiment_results]
        df['sentiment_neutral'] = [r['neutral'] for r in sentiment_results]
        df['sentiment_confidence'] = [r['confidence'] for r in sentiment_results]

        logger.info(f"Added sentiment analysis to DataFrame for column: {text_column}")
        return df
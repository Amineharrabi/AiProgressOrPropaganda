"""
Text preprocessing module for AI Hype Detection
"""

import re
import logging
from typing import List, Dict, Any
import pandas as pd

logger = logging.getLogger(__name__)

class TextPreprocessor:
    """
    Text preprocessing utilities
    """
    
    def __init__(self):
        """Initialize text preprocessor"""
        self.ai_keywords = [
            'artificial intelligence', 'machine learning', 'deep learning',
            'neural network', 'AI', 'ML', 'DL', 'GPT', 'LLM', 'transformer',
            'chatbot', 'automated', 'intelligence', 'algorithm', 'data science',
            'computer vision', 'natural language processing', 'NLP'
        ]
        logger.info("Text preprocessor initialized")
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        if not text or pd.isna(text):
            return ""
        
        # Convert to lowercase
        text = str(text).lower()
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?-]', ' ', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def extract_ai_keywords(self, text: str) -> Dict[str, int]:
        """
        Extract AI-related keywords from text
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with keyword counts
        """
        if not text or pd.isna(text):
            return {}
        
        cleaned_text = self.clean_text(text)
        keyword_counts = {}
        
        for keyword in self.ai_keywords:
            count = cleaned_text.count(keyword.lower())
            if count > 0:
                keyword_counts[keyword] = count
        
        return keyword_counts
    
    def count_ai_keywords(self, text: str) -> int:
        """
        Count total AI-related keywords in text
        
        Args:
            text: Text to analyze
            
        Returns:
            Total count of AI keywords
        """
        keywords = self.extract_ai_keywords(text)
        return sum(keywords.values())
    
    def preprocess_dataframe(self, df: pd.DataFrame, text_columns: List[str]) -> pd.DataFrame:
        """
        Preprocess text columns in a DataFrame
        
        Args:
            df: DataFrame to preprocess
            text_columns: List of text column names
            
        Returns:
            Preprocessed DataFrame
        """
        result_df = df.copy()
        
        for col in text_columns:
            if col in result_df.columns:
                # Clean text
                result_df[f'{col}_clean'] = result_df[col].apply(self.clean_text)
                
                # Count AI keywords
                result_df[f'{col}_ai_keyword_count'] = result_df[col].apply(self.count_ai_keywords)
        
        logger.info(f"Preprocessed text columns: {text_columns}")
        return result_df
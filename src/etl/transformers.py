"""
Data transformers for ETL pipeline
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, date
import re

logger = logging.getLogger(__name__)

class DataTransformer:
    """Data transformation component for ETL pipeline"""
    
    def __init__(self):
        """Initialize data transformer"""
        self.transformation_rules = self._setup_transformation_rules()
        
    def _setup_transformation_rules(self) -> Dict[str, Any]:
        """Setup transformation rules for each data source"""
        return {
            'yahoo_finance': {
                'date_columns': ['Date'],
                'numeric_columns': ['Open', 'High', 'Low', 'Close', 'Volume', 'DailyReturn', 'Volatility'],
                'categorical_columns': ['Ticker', 'CompanyName', 'Sector', 'Industry', 'Trend'],
                'derived_columns': self._create_finance_derivations
            },
            'reddit': {
                'date_columns': ['created_utc'],
                'numeric_columns': ['score', 'num_comments', 'upvote_ratio'],
                'categorical_columns': ['subreddit', 'author'],
                'text_columns': ['title', 'selftext', 'full_text'],
                'derived_columns': self._create_social_derivations
            },
            'hackernews': {
                'date_columns': ['created_at'],
                'numeric_columns': ['points', 'num_comments'],
                'categorical_columns': ['author', 'source_type'],
                'text_columns': ['title', 'full_text'],
                'derived_columns': self._create_tech_derivations
            },
            'gdelt': {
                'date_columns': ['published_date'],
                'numeric_columns': ['tone'],
                'categorical_columns': ['domain', 'source_country', 'language', 'tone_category'],
                'text_columns': ['title', 'full_text'],
                'derived_columns': self._create_news_derivations
            },
            'arxiv': {
                'date_columns': ['published', 'publication_date'],
                'numeric_columns': [],
                'categorical_columns': ['category', 'primary_category'],
                'text_columns': ['title', 'summary', 'full_text'],
                'derived_columns': self._create_research_derivations
            },
            'huggingface': {
                'date_columns': ['last_modified', 'created_date'],
                'numeric_columns': ['downloads', 'likes', 'engagement_score'],
                'categorical_columns': ['pipeline_tag', 'library_name', 'model_type'],
                'text_columns': ['name', 'description', 'full_text'],
                'derived_columns': self._create_model_derivations
            },
            'github': {
                'date_columns': ['created_at', 'updated_at', 'created_date', 'updated_date'],
                'numeric_columns': ['stars', 'forks', 'open_issues', 'activity_score'],
                'categorical_columns': ['language', 'search_query'],
                'text_columns': ['name', 'description', 'full_text'],
                'derived_columns': self._create_code_derivations
            },
            'google_news': {
                'date_columns': ['published_date'],
                'numeric_columns': ['ai_keyword_count', 'positive_indicators', 'negative_indicators'],
                'categorical_columns': ['source', 'search_term'],
                'text_columns': ['title', 'summary', 'full_text'],
                'derived_columns': self._create_news_derivations
            },
            'semantic_scholar': {
                'date_columns': ['publication_date', 'publication_date_parsed'],
                'numeric_columns': ['citation_count', 'reference_count', 'author_count'],
                'categorical_columns': ['venue', 'fields_of_study'],
                'text_columns': ['title', 'abstract', 'full_text'],
                'derived_columns': self._create_academic_derivations
            }
        }
    
    def transform_source_data(self, source_type: str, data: pd.DataFrame) -> pd.DataFrame:
        """Transform data from a specific source"""
        try:
            if data.empty:
                return data
            
            logger.info(f"Transforming data from {source_type} ({len(data)} records)")
            
            # Make a copy to avoid modifying original
            transformed = data.copy()
            
            # Apply source-specific transformations
            if source_type in self.transformation_rules:
                rules = self.transformation_rules[source_type]
                transformed = self._apply_transformation_rules(transformed, rules)
            
            # Apply common transformations
            transformed = self._apply_common_transformations(transformed, source_type)
            
            # Add transformation metadata
            transformed = self._add_transformation_metadata(transformed, source_type)
            
            logger.info(f"Successfully transformed {len(transformed)} records from {source_type}")
            return transformed
            
        except Exception as e:
            logger.error(f"Error transforming {source_type} data: {e}")
            raise
    
    def _apply_transformation_rules(self, data: pd.DataFrame, rules: Dict[str, Any]) -> pd.DataFrame:
        """Apply source-specific transformation rules"""
        
        # Date column transformations
        for date_col in rules.get('date_columns', []):
            if date_col in data.columns:
                data[date_col] = pd.to_datetime(data[date_col], errors='coerce')
        
        # Numeric column transformations
        for num_col in rules.get('numeric_columns', []):
            if num_col in data.columns:
                data[num_col] = pd.to_numeric(data[num_col], errors='coerce')
        
        # Categorical column transformations
        for cat_col in rules.get('categorical_columns', []):
            if cat_col in data.columns:
                data[cat_col] = data[cat_col].astype('category')
        
        # Apply derived column functions
        if 'derived_columns' in rules and rules['derived_columns']:
            data = rules['derived_columns'](data)
        
        return data
    
    def _apply_common_transformations(self, data: pd.DataFrame, source_type: str) -> pd.DataFrame:
        """Apply common transformations across all sources"""
        
        # Standardize text columns
        text_columns = ['title', 'text_content', 'full_text', 'summary', 'description']
        for col in text_columns:
            if col in data.columns:
                data[col] = data[col].astype(str).str.strip()
                data[col] = data[col].replace(['nan', 'None', ''], '')
        
        return data
    
    def _add_transformation_metadata(self, data: pd.DataFrame, source_type: str) -> pd.DataFrame:
        """Add transformation metadata"""
        
        data['transformed_at'] = datetime.now()
        data['transformation_source'] = source_type
        data['transformation_version'] = '1.0'
        
        if 'data_quality_score' not in data.columns:
            data['data_quality_score'] = 1.0
        
        return data
    
    def _create_finance_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for financial data"""
        
        if 'Close' in data.columns and 'Open' in data.columns:
            data['price_change'] = data['Close'] - data['Open']
            data['price_change_pct'] = (data['price_change'] / data['Open']) * 100
        
        if 'Volume' in data.columns:
            data['volume_ma_20'] = data['Volume'].rolling(window=20, min_periods=1).mean()
            data['volume_ratio'] = data['Volume'] / data['volume_ma_20']
        
        return data
    
    def _create_social_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for social media data"""
        
        if 'full_text' in data.columns:
            data['text_word_count'] = data['full_text'].str.split().str.len()
            data['has_ai_keywords'] = data['full_text'].str.contains(
                r'\b(ai|artificial intelligence|machine learning|deep learning|neural|chatgpt|gpt)\b', 
                case=False, na=False
            ).astype(int)
        
        return data
    
    def _create_tech_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for tech/community data"""
        
        if 'full_text' in data.columns:
            data['tech_density'] = data['full_text'].str.lower().str.count(
                r'\b(ai|ml|api|framework|library|algorithm|model|dataset)\b'
            )
        
        return data
    
    def _create_news_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for news data"""
        
        if 'full_text' in data.columns:
            data['news_mentions'] = data['full_text'].str.lower().str.count(
                r'\b(ai|artificial intelligence|machine learning|breakthrough|innovation)\b'
            )
        
        return data
    
    def _create_research_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for research data"""
        
        if 'full_text' in data.columns:
            data['research_terminology'] = data['full_text'].str.lower().str.count(
                r'\b(methodology|evaluation|benchmark|performance|state-of-the-art|SOTA)\b'
            )
        
        return data
    
    def _create_model_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for model data"""
        
        if 'downloads' in data.columns:
            data['download_tier'] = pd.cut(
                data['downloads'], 
                bins=[0, 100, 1000, 10000, float('inf')],
                labels=['low', 'medium', 'high', 'viral']
            )
        
        return data
    
    def _create_code_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for code repository data"""
        
        if 'language' in data.columns:
            data['is_mainstream_lang'] = data['language'].isin(['Python', 'JavaScript', 'Java', 'C++']).astype(int)
        
        if 'stars' in data.columns and 'forks' in data.columns:
            data['engagement_ratio'] = data['forks'] / (data['stars'] + 1)
            data['community_activity'] = data['stars'] + (data['forks'] * 2)
        
        return data
    
    def _create_academic_derivations(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create derived columns for academic data"""
        
        if 'full_text' in data.columns:
            data['academic_depth'] = data['full_text'].str.count(
                r'\b(methodology|analysis|evaluation|statistical|significance)\b'
            )
        
        return data
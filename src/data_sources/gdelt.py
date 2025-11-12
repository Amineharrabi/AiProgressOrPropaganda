"""
GDELT data connector for global news analysis
"""

import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from gdeltdoc import GdeltDoc, Filters
from .base import BaseDataSource, DataSourceError


logger = logging.getLogger(__name__)

class GdeltConnector(BaseDataSource):
    """GDELT data source connector for global news"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.gd = GdeltDoc()
        
        #
        # --- THIS IS THE FIX ---
        # Instead of a single string with "OR", we pass a list.
        # gdeltdoc will correctly build the boolean OR query from this list.
        # We include quotes for multi-word phrases we want to match exactly.
        #
        default_query = [
            'artificial intelligence', 
            '"machine learning"', 
            'AI', 
            '"deep learning"'
        ]
        
        self.query = config.get('query', default_query)
        self.max_records = config.get('max_records', 250)
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from GDELT using gdeltdoc library"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting GDELT data from {start_date.date()} to {end_date.date()}")
            
            # Create filters using gdeltdoc
            filters = Filters(
                keyword=self.query,  # self.query is now the list of strings
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d'),
                num_records=self.max_records
            )
            
            logger.debug(f"GDELT filters: keyword={self.query}, dates={start_date.date()} to {end_date.date()}")
            
            # Fetch articles using gdeltdoc
            try:
                df = self.gd.article_search(filters)
                logger.debug(f"Retrieved {len(df) if df is not None else 0} articles from GDELT")
                
            except Exception as e:
                logger.warning(f"GDELT article_search error: {e}")
                return self._get_empty_dataframe()

            if df is None or df.empty:
                logger.warning("No GDELT articles retrieved")
                return self._get_empty_dataframe()
            
            # Rename columns to match our schema
            df = self._standardize_columns(df)

            # Save RAW snapshot to data lake before derived features
            try:
                # Best-effort import if BaseDataSource placeholder is used
                saver = getattr(self, "_save_raw_to_datalake", None)
                if callable(saver):
                    saver(df.copy(), table_name='raw_gdelt')
            except Exception as e:
                logger.warning(f"Could not save raw_gdelt: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"✓ Extracted {len(df)} total GDELT articles")
            return df
            
        except Exception as e:
            logger.error(f"✗ Error in GDELT extraction: {e}", exc_info=True)
            return self._get_empty_dataframe()
    # Add this to GdeltConnector class
    def cleanup(self):
        """Placeholder cleanup method"""
        pass
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names from gdeltdoc to our schema"""
        
        # Clean any UTF-8 issues in the dataframe before processing
        for col in df.columns:
            if df[col].dtype == 'object':
                # Apply UTF-8 cleaning to all string columns using base class method
                df[col] = df[col].apply(lambda x: self._clean_utf8_string(x) if isinstance(x, (str, bytes)) else x)
        
        # gdeltdoc returns: url, url_mobile, title, seendate, socialimage, domain, language, sourcecountry
        column_mapping = {
            'url': 'url',
            'title': 'title',
            'seendate': 'published_date',
            'socialimage': 'image_url',
            'domain': 'domain',
            'language': 'language',
            'sourcecountry': 'source_country'
        }
        
        # Rename columns
        df = df.rename(columns=column_mapping)
        
        # Add id column (use url as id)
        df['id'] = df['url']
        
        # Add missing columns with default values
        # GDELT Doc API (v2) doesn't provide tone, so we add it as a placeholder.
        # Note: The GDELT GKG list provides tone, but gdeltdoc accesses the Doc API.
        if 'tone' not in df.columns:
            df['tone'] = 0.0  # Use float for numeric consistency
        if 'tone_classification' not in df.columns:
            df['tone_classification'] = ''
        if 'event_base_url' not in df.columns:
            df['event_base_url'] = ''
            
        return df
    
    
    def _get_empty_dataframe(self) -> pd.DataFrame:
        """Return empty DataFrame with correct schema"""
        return pd.DataFrame(columns=[
            'id', 'title', 'url', 'domain', 'language', 
            'published_date', 'tone', 'source_country',
            'tone_classification', 'event_base_url',
            'image_url', 'full_text', 'text_length', 'sentiment_score',
            'tone_category', 'is_us_source', 'is_english', 'domain_type'
        ])
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine title and URL for analysis (GDELT Doc doesn't provide body)
        df['full_text'] = df['title'].fillna('') + ' ' + df['url'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        
        # Parse published date (seendate format: YYYYMMDDHHMMSS)
        df['published_date'] = pd.to_datetime(df['published_date'], format='%Y%m%d%H%M%S', errors='coerce')
        
        # Tone analysis (based on our placeholder 'tone' column)
        df['sentiment_score'] = pd.to_numeric(df['tone'], errors='coerce').fillna(0)
        df['tone_category'] = df['sentiment_score'].apply(self._categorize_tone)
        
        # Geographic analysis
        df['is_us_source'] = (df['source_country'] == 'US').astype(int)
        df['is_english'] = (df['language'] == 'en').astype(int)
        
        # Domain analysis
        df['domain_type'] = df['domain'].apply(self._categorize_domain)
        
        return df
    
    def _categorize_tone(self, tone: float) -> str:
        """Categorize tone score"""
        # This categorization is based on GDELT's typical -10 to +10 scale
        # Even though we default to 0, this logic is correct if real tone is ever populated
        if tone > 2:
            return 'positive'
        elif tone < -2:
            return 'negative'
        else:
            return 'neutral'
    
    def _categorize_domain(self, domain: str) -> str:
        """Categorize news domain"""
        if not domain:
            return 'unknown'
        
        domain = domain.lower()
        
        if any(word in domain for word in ['reuters', 'ap', 'bbc', 'cnn', 'nytimes', 'washingtonpost', 'euronews', 'aljazeera']):
            return 'major_news'
        elif any(word in domain for word in ['techcrunch', 'tech', 'wired', 'arstechnica', 'theverge', 'cnet']):
            return 'tech_news'
        elif any(word in domain for word in ['blog', 'medium', 'wordpress', 'substack']):
            return 'blog'
        elif any(word in domain for word in ['.gov', '.mil', '.edu']):
            return 'institutional'
        else:
            return 'other'
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for GDELT data"""
        return [
            'id', 'title', 'url', 'domain', 'language', 
            'published_date', 'tone', 'source_country'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'url': 'string',
            'domain': 'string',
            'language': 'string',
            'published_date': 'datetime',
            'tone': 'numeric',
            'source_country': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'published_date': 'date',
            'title': 'text_content',
            'domain': 'source_domain',
            'source_country': 'source_country',
            'tone': 'sentiment_score'
        }
"""
Google News data connector for news analysis
"""

import requests
import feedparser
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import time
from urllib.parse import quote
import os
import re
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class GoogleNewsConnector(BaseDataSource):
    """Google News data source connector"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.search_terms = config.get('search_terms', ['artificial intelligence', 'AI', 'machine learning'])
        self.companies = config.get('companies', [])
        # Merge companies into search pool
        self._all_terms = list(dict.fromkeys(self.search_terms + self.companies))
        self.base_url = "https://news.google.com/rss"
        self.api_key = os.getenv('GOOGLE_NEWS_API_KEY')
        # Allow custom AI keywords from config for derived features
        self.ai_keywords = config.get('ai_keywords', [
            'artificial intelligence', 'machine learning', 'deep learning', 
            'neural network', 'AI', 'GPT', 'ChatGPT', 'OpenAI', 'Google AI'
        ])

        if self.api_key:
            logger.info("Google News API key configured")
        else:
            logger.info("Google News using RSS feed (no API key required)")
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from Google News"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting Google News data from {start_date.date()} to {end_date.date()}")
            
            all_articles = []
            
            # Search for each term
            for term in self._all_terms:
                try:
                    articles = self._search_term(term, start_date, end_date)
                    if articles:
                        all_articles.extend(articles)
                        logger.debug(f"Retrieved {len(articles)} articles for '{term}'")
                    time.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    logger.error(f"Error searching term '{term}': {e}")
                    continue
            
            if not all_articles:
                # Hybrid mode: log and return empty DataFrame instead of fatal error
                logger.warning("No Google News articles retrieved")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(all_articles)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_google_news')
            except Exception as e:
                logger.warning(f"Could not save raw_google_news: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"Extracted {len(df)} total Google News articles")
            return df
            
        except Exception as e:
            # Hybrid mode: best-effort; log and return empty DataFrame
            logger.error(f"Error in Google News extraction: {e}")
            return pd.DataFrame()
    
    def _search_term(self, term: str, start_date: datetime, 
                    end_date: datetime) -> List[Dict]:
        """Search for articles using a specific term"""
        
        articles = []
        
        # Build RSS feed URL
        search_term = quote(term)
        rss_url = f"{self.base_url}/search?q={search_term}&hl=en-US&gl=US&ceid=US:en"
        
        try:
            response = requests.get(rss_url, timeout=30)
            
            if response.status_code == 200:
                feed = feedparser.parse(response.content)
                
                for entry in feed.entries:
                    try:
                        # Parse published date
                        pub_date = None
                        if hasattr(entry, 'published_parsed'):
                            pub_date = datetime(*entry.published_parsed[:6])
                        elif hasattr(entry, 'published'):
                            pub_date = pd.to_datetime(entry.published, errors='coerce')
                        
                        # Clean UTF-8 issues in text fields
                        title = entry.get('title', '')
                        summary = entry.get('summary', '')
                        author = entry.get('author', 'unknown')
                        source_title = getattr(entry, 'source', {}).get('title', 'Google News')
                        
                        article = {
                            'id': entry.get('id', entry.get('link', '')),
                            'title': self._clean_utf8_string(title) if isinstance(title, (str, bytes)) else title,
                            'link': entry.get('link', ''),
                            'summary': self._clean_utf8_string(summary) if isinstance(summary, (str, bytes)) else summary,
                            'published': pub_date.isoformat() if pub_date else None,
                            'author': self._clean_utf8_string(author) if isinstance(author, (str, bytes)) else author,
                            'source': self._clean_utf8_string(source_title) if isinstance(source_title, (str, bytes)) else source_title,
                            'search_term': term
                        }
                        articles.append(article)
                        
                    except Exception as e:
                        logger.warning(f"Error parsing Google News entry: {e}")
                        continue
                        
        except Exception as e:
            logger.warning(f"Error fetching Google News RSS for term '{term}': {e}")
        
        return articles
    
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine title and summary
        df['full_text'] = df['title'].fillna('') + ' ' + df['summary'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        
        # Parse published date
        df['published_date'] = pd.to_datetime(df['published'], errors='coerce')
        
        # AI-related keywords detection
        df['ai_keyword_count'] = 0
        pattern_flags = re.IGNORECASE
        for keyword in self.ai_keywords:
            df['ai_keyword_count'] += df['full_text'].str.count(keyword, flags=pattern_flags)
        
        # Sentiment indicators
        positive_words = ['breakthrough', 'revolutionary', 'innovative', 'amazing']
        negative_words = ['concern', 'risk', 'danger', 'threat', 'replacement']
        
        df['positive_indicators'] = df['full_text'].str.count('|'.join(positive_words), flags=pattern_flags)
        df['negative_indicators'] = df['full_text'].str.count('|'.join(negative_words), flags=pattern_flags)
        df['sentiment_score'] = df['positive_indicators'] - df['negative_indicators']
        
        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for Google News data"""
        return [
            'id', 'title', 'link', 'summary', 'published', 
            'author', 'source', 'search_term'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'link': 'string',
            'summary': 'string',
            'published': 'string',
            'author': 'string',
            'source': 'string',
            'search_term': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'published': 'date',
            'title': 'text_content',
            'link': 'url',
            'source': 'source_name',
            'author': 'author_name'
        }
"""
Semantic Scholar data connector for academic paper analysis
(Refactored to use 'semanticscholar' library)
"""
import time
import re
import pandas as pd
import numpy as np  # Added for _add_derived_features
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import os
from semanticscholar import SemanticScholar  # Use the official library
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class SemanticScholarConnector(BaseDataSource):
    """Semantic Scholar data source connector for academic research"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_key = os.getenv('SEMANTIC_SCHOLAR_API_KEY') or config.get('api_key', None)
        
        # Initialize the official Semantic Scholar client
        # It handles API key, retries (default), and timeout
        self.sch = SemanticScholar(api_key=self.api_key, timeout=30)
        
        self.search_queries = config.get('search_queries', [
            'artificial intelligence'
            'machine learning',
            'deep learning',
            'neural networks',
            'LLM',
            'large language model',
            'semiconductor',
            'chip',
            'computer vision',
            'natural language processing',
            'AI',
        ])
        
        # This limit matches the hardcoded 'limit: 20' in the original _search_papers
        self.limit_per_query = config.get('limit_per_query', 50) 

        if self.api_key:
            logger.info("Semantic Scholar client initialized with API key")
        else:
            logger.warning("No Semantic Scholar API key provided - rate limits will apply")
    
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from Semantic Scholar"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting Semantic Scholar data from {start_date.date()} to {end_date.date()}")
            
            all_papers = []
            
            # Search for papers using each query
            for query in self.search_queries:
                try:
                    papers = self._search_papers(query, start_date, end_date)
                    time.sleep(5)
                    if papers:
                        all_papers.extend(papers)
                        logger.debug(f"Retrieved {len(papers)} papers for query '{query}'")
                        time.sleep(1) 
                    # handles rate limiting and retries automatically.
                except Exception as e:
                    logger.error(f"Error searching query '{query}': {e}")
                    continue
            
            if not all_papers:
                # Use warning instead of raising an error to allow empty dataframes
                logger.warning("No Semantic Scholar papers retrieved")
                return self._get_empty_dataframe() # Return empty df
            
            # Convert to DataFrame
            df = pd.DataFrame(all_papers)
            
            # Remove duplicates based on 'id' (paperId)
            df = df.drop_duplicates(subset='id')

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_semantic_scholar')
            except Exception as e:
                logger.warning(f"Could not save raw_semantic_scholar: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"✓ Extracted {len(df)} total Semantic Scholar papers")
            return df
            
        except Exception as e:
            logger.error(f"✗ Error in Semantic Scholar extraction: {e}", exc_info=True)
            raise DataSourceError(f"Semantic Scholar extraction failed: {e}")
    
    def _search_papers(self, query: str, start_date: datetime, 
                       end_date: datetime) -> List[Dict]:
        """Search for papers using 'semanticscholar' library"""
        
        papers_list = []
        
        # Format dates for 'publication_date_or_year' (more precise than just 'year')
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        date_range = f"{start_str}:{end_str}"
        
        # Define all fields needed by the class (for _add_derived_features etc.)
        required_fields = [
            'paperId', 'title', 'abstract', 'year', 'publicationDate', 'venue',
            'citationCount', 'referenceCount', 'influentialCitationCount',
            'authors', 'publicationTypes', 'fieldsOfStudy', 'isOpenAccess',
            'openAccessPdf', 'externalIds'
        ]
        
        try:
            # Use the library's search_paper method
            results = self.sch.search_paper(
                query=query,
                publication_date_or_year=date_range,
                fields=required_fields,
                limit=self.limit_per_query 
            )
            
            # results.items contains the first page (up to 'limit')
            for paper in results.items:
                try:
                    # Convert the 'Paper' object to the dict format 
                    # expected by the rest of the class
                    
                    authors = paper.authors or []
                    author_names = [author.name for author in authors if author.name]
                    
                    pdf_info = paper.openAccessPdf or {}
                    has_pdf = bool(pdf_info.get('url'))
                    
                    pub_types = paper.publicationTypes or []
                    fields_study = paper.fieldsOfStudy or []

                    # Clean UTF-8 issues in text fields
                    title = paper.title
                    abstract = paper.abstract
                    venue = paper.venue
                    
                    paper_data = {
                        'id': paper.paperId,
                        'title': self._clean_utf8_string(title) if isinstance(title, (str, bytes)) else title,
                        'abstract': self._clean_utf8_string(abstract) if isinstance(abstract, (str, bytes)) else abstract,
                        'year': paper.year,
                        'publication_date': paper.publicationDate,
                        'venue': self._clean_utf8_string(venue) if isinstance(venue, (str, bytes)) else venue,
                        'citation_count': paper.citationCount,
                        'reference_count': paper.referenceCount,
                        'influential_citation_count': paper.influentialCitationCount,
                        'authors': ', '.join(author_names),
                        'author_count': len(author_names),
                        'publication_types': ', '.join(pub_types),
                        'fields_of_study': ', '.join(fields_study),
                        'is_open_access': paper.isOpenAccess,
                        'has_pdf': has_pdf,
                        'search_query': query,
                        'external_ids': str(paper.externalIds or {}),
                        'primary_location': str(getattr(paper, 'primaryLocation', {})) # 'primaryLocation' may not be a default field
                    }
                    papers_list.append(paper_data)
                    
                except Exception as e:
                    logger.warning(f"Error parsing Semantic Scholar paper object: {e} (Paper: {paper.paperId})")
                    continue
                    
        except Exception as e:
            logger.warning(f"Error searching Semantic Scholar papers with library: {e}")
        
        return papers_list


    def _get_empty_dataframe(self) -> pd.DataFrame:
        """Return empty DataFrame with correct schema"""
        # Schema derived from _add_derived_features and _search_papers
        cols = [
            'id', 'title', 'abstract', 'year', 'publication_date', 'venue',
            'citation_count', 'reference_count', 'influential_citation_count',
            'authors', 'author_count', 'publication_types', 'fields_of_study',
            'is_open_access', 'has_pdf', 'search_query', 'external_ids',
            'primary_location', 'full_text', 'text_length', 
            'publication_date_parsed', 'impact_score', 'h_index_contribution',
            'open_access_score', 'ai_keyword_count', 'breakthrough_language',
            'research_quality_score', 'recency_score'
        ]
        return pd.DataFrame(columns=cols)

    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis (Unchanged from original)"""
        
        # Combine title and abstract
        df['full_text'] = df['title'].fillna('') + ' ' + df['abstract'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        
        # Parse publication date
        df['publication_date_parsed'] = pd.to_datetime(df['publication_date'], errors='coerce')
        
        # Calculate impact metrics
        df['impact_score'] = (df['citation_count'] + df['influential_citation_count'] * 2) / (df['reference_count'] + 1)
        df['h_index_contribution'] = np.log1p(df['citation_count'])
        df['open_access_score'] = df['is_open_access'].astype(int) + df['has_pdf'].astype(int) * 0.5
        
        # AI-related analysis
        ai_keywords = [
            'artificial intelligence', 'machine learning', 'deep learning', 
            'neural network', 'transformer','BERT', 'LSTM', 'CNN',
            'computer vision', 'natural language processing', 'reinforcement learning',
            'generative AI', 'large language model', 'diffusion model'
        ]
        
        df['ai_keyword_count'] = 0
        for keyword in ai_keywords:
            df['ai_keyword_count'] += df['full_text'].str.count(keyword, flags=re.IGNORECASE)        
        # Academic sentiment indicators
        breakthrough_terms = ['novel', 'breakthrough', 'state-of-the-art', 'SOTA', 'first time', 'unprecedented']
        df['breakthrough_language'] = df['full_text'].str.count('|'.join(breakthrough_terms), flags=re.IGNORECASE)        
        # Research quality indicators
        df['research_quality_score'] = (
            df['citation_count'] * 0.4 + 
            df['influential_citation_count'] * 0.3 + 
            df['author_count'] * 0.2 + 
            df['reference_count'] * 0.1
        ) / 100
        
        # Trend analysis
        current_year = datetime.now().year
        # Ensure year is numeric and fill NaNs before subtraction
        df['year'] = pd.to_numeric(df['year'], errors='coerce')
        df['recency_score'] = np.maximum(0, (current_year - df['year'].fillna(current_year)) * -0.1 + 1)
        
        return df
    def cleanup(self):
        """Placeholder cleanup method"""
        pass
    def get_required_columns(self) -> List[str]:
        """Return required columns for Semantic Scholar data"""
        return [
            'id', 'title', 'abstract', 'year', 'venue', 'citation_count',
            'authors', 'search_query', 'full_text'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'abstract': 'string',
            'year': 'numeric',
            'venue': 'string',
            'citation_count': 'numeric',
            'authors': 'string',
            'search_query': 'string',
            'full_text': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'year': 'publication_year',
            'venue': 'journal_venue',
            'citation_count': 'citation_impact',
            'authors': 'author_names',
            'search_query': 'research_topic',
            'title': 'text_content',
            'abstract': 'abstract_text'
        }
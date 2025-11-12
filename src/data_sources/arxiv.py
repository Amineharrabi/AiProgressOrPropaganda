"""
arXiv data connector for research paper analysis
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote
import re
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class ArxivConnector(BaseDataSource):
    """arXiv data source connector for research papers"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = "http://export.arxiv.org/api/query"
        self.categories = config.get('categories', ['cs.AI', 'cs.LG', 'cs.CV', 'cs.CL', 'stat.ML'])
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from arXiv"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting arXiv data from {start_date.date()} to {end_date.date()}")
            
            all_papers = []
            
            # Search for papers in each category
            for category in self.categories:
                try:
                    papers = self._search_category(category, start_date, end_date)
                    if papers:
                        all_papers.extend(papers)
                        logger.debug(f"Retrieved {len(papers)} papers from {category}")
                    time.sleep(5)  # arXiv rate limit
                    
                except Exception as e:
                    logger.error(f"Error searching category {category}: {e}")
                    continue
            
            if not all_papers:
                raise DataSourceError("No arXiv papers retrieved")
            
            # Convert to DataFrame
            df = pd.DataFrame(all_papers)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_arxiv')
            except Exception as e:
                logger.warning(f"Could not save raw_arxiv: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"Extracted {len(df)} total arXiv papers")
            return df
            
        except Exception as e:
            logger.error(f"Error in arXiv extraction: {e}")
            raise DataSourceError(f"arXiv extraction failed: {e}")
    
    def _search_category(self, category: str, start_date: datetime, 
                        end_date: datetime) -> List[Dict]:
        """Search for papers in a specific category"""
        
        papers = []
        
        # Format dates for arXiv API
        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')
        
        # Build search query
        query = f"cat:{category} AND submittedDate:[{start_str} TO {end_str}]"
        encoded_query = quote(query)
        
        params = {
            'search_query': encoded_query,
            'start': 0,
            'max_results': 50,  # Reduced for testing
            'sortBy': 'submittedDate',
            'sortOrder': 'descending'
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=60)
            
            if response.status_code == 200:
                papers = self._parse_arxiv_xml(response.text, category)
            else:
                logger.warning(f"arXiv API returned status {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error querying arXiv for {category}: {e}")
        
        return papers
    
    def _parse_arxiv_xml(self, xml_content: str, category: str) -> List[Dict]:
        """Parse arXiv XML response"""
        
        papers = []
        
        try:
            root = ET.fromstring(xml_content)
            
            # Define namespaces
            namespaces = {
                'atom': 'http://www.w3.org/2005/Atom',
                'arxiv': 'http://arxiv.org/schemas/atom'
            }
            
            entries = root.findall('atom:entry', namespaces)
            
            for entry in entries:
                try:
                    # Extract basic information
                    # Clean UTF-8 issues in text fields
                    title = entry.find('atom:title', namespaces).text if entry.find('atom:title', namespaces) is not None else ''
                    summary = entry.find('atom:summary', namespaces).text if entry.find('atom:summary', namespaces) is not None else ''
                    authors = self._get_authors(entry, 'atom:author', namespaces)
                    journal_ref = entry.find('arxiv:journal_ref', namespaces)
                    journal_ref = journal_ref.attrib.get('#text', '') if journal_ref is not None else ''
                    doi = entry.find('arxiv:doi', namespaces)
                    doi = doi.attrib.get('#text', '') if doi is not None else ''
                    comment = entry.find('arxiv:comment', namespaces)
                    comment = comment.attrib.get('#text', '') if comment is not None else ''
                    
                    paper_data = {
                        'id': entry.find('atom:id', namespaces).text if entry.find('atom:id', namespaces) is not None else '',
                        'title': self._clean_utf8_string(title) if isinstance(title, (str, bytes)) else title,
                        'summary': self._clean_utf8_string(summary) if isinstance(summary, (str, bytes)) else summary,
                        'published': entry.find('atom:published', namespaces).text if entry.find('atom:published', namespaces) is not None else '',
                        'updated': entry.find('atom:updated', namespaces).text if entry.find('atom:updated', namespaces) is not None else '',
                        'authors': self._clean_utf8_string(authors) if isinstance(authors, (str, bytes)) else authors,
                        'category': category,
                        'journal_ref': self._clean_utf8_string(journal_ref) if isinstance(journal_ref, (str, bytes)) else journal_ref,
                        'doi': self._clean_utf8_string(doi) if isinstance(doi, (str, bytes)) else doi,
                        'comment': self._clean_utf8_string(comment) if isinstance(comment, (str, bytes)) else comment
                    }
                    papers.append(paper_data)
                    
                except Exception as e:
                    logger.warning(f"Error parsing arXiv entry: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing arXiv XML: {e}")
        
        return papers
    
    def _get_text(self, element: ET.Element, xpath: str, namespaces: Dict) -> str:
        """Get text content from XML element"""
        try:
            found = element.find(xpath, namespaces)
            return found.text if found is not None and found.text else ''
        except:
            return ''
    
    def _get_authors(self, element: ET.Element, xpath: str, namespaces: Dict) -> str:
        """Get authors as comma-separated string"""
        try:
            authors = element.findall(xpath, namespaces)
            author_names = []
            for author in authors:
                name_elem = author.find('atom:name', namespaces)
                if name_elem is not None and name_elem.text:
                    author_names.append(name_elem.text.strip())
            return ', '.join(author_names)
        except:
            return ''
    
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine title and summary
        df['full_text'] = df['title'].fillna('') + ' ' + df['summary'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        
        # Extract publication dates
        df['publication_date'] = pd.to_datetime(df['published'], errors='coerce')
        
        # AI-related keywords detection
        ai_keywords = [
            'artificial intelligence', 'machine learning', 'deep learning', 
            'neural network', 'GPT', 'transformer', 'BERT', 'LSTM', 'CNN',
            'computer vision', 'natural language processing'
        ]
        
        df['ai_keyword_count'] = 0
        for keyword in ai_keywords:
            # Pandas StringMethods.count has signature count(pat, flags=0)
            # Use regex with IGNORECASE to avoid unsupported 'case' argument error.
            df['ai_keyword_count'] += df['full_text'].str.count(keyword, flags=re.IGNORECASE)

        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for arXiv data"""
        return [
            'id', 'title', 'summary', 'published', 'author', 
            'category', 'full_text'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'summary': 'string',
            'published': 'string',
            'author': 'string',
            'category': 'string',
            'full_text': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'published': 'date',
            'title': 'text_content',
            'author': 'source_author',
            'category': 'subject_area'
        }
"""
HuggingFace data connector for model analysis - FIXED VERSION
"""

import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
import logging
import time
import os
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class HuggingFaceConnector(BaseDataSource):
    """HuggingFace data source connector for AI models"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = "https://huggingface.co/api"
        self.model_types = config.get('model_types', ['text-classification', 'text-generation'])
        self.search_query = config.get('search_query', '')  # Allow empty search

        # HuggingFace API token (optional - for higher rate limits)
        self.api_token = os.getenv('HUGGINGFACE_API_TOKEN') or config.get('api_token', None)

        if self.api_token:
            self.session.headers.update({'Authorization': f'Bearer {self.api_token}'})
            logger.info("HuggingFace API token configured")
        else:
            logger.info("No HuggingFace API token provided - using public API")
    
    def extract(self, start_date: Optional[datetime] = None,
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """
        Extract data from HuggingFace.

        Soft-fail semantics:
        - If no models are retrieved, return an empty DataFrame with a warning.
        - Do not raise DataSourceError; allow the pipeline to continue.
        """
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
        
        # FIXED: Make dates timezone-aware (UTC) for comparison
        if start_date.tzinfo is None:
            start_date = start_date.replace(tzinfo=timezone.utc)
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)

        try:
            logger.info(f"Extracting HuggingFace data from {start_date.date()} to {end_date.date()}")

            all_models: List[Dict[str, Any]] = []

            # Search for models in each type
            for model_type in self.model_types:
                try:
                    models = self._search_models(model_type, start_date, end_date)
                    if models:
                        all_models.extend(models)
                        logger.info(f"Retrieved {len(models)} models for type '{model_type}'")
                    else:
                        logger.warning(f"No models found for type '{model_type}'")
                    time.sleep(1)  # modest rate limiting
                except Exception as e:
                    logger.warning(f"Error searching model type '{model_type}': {e}")
                    continue

            # Also search general AI models
            try:
                general_models = self._search_general_models(start_date, end_date)
                if general_models:
                    all_models.extend(general_models)
                    logger.info(f"Retrieved {len(general_models)} general AI models")
                else:
                    logger.warning("No general AI models found")
            except Exception as e:
                logger.warning(f"Error searching general models: {e}")

            if not all_models:
                logger.warning("No HuggingFace models retrieved; continuing with empty dataset")
                return pd.DataFrame()

            # Remove duplicates based on model ID
            unique_models = {model['id']: model for model in all_models}
            all_models = list(unique_models.values())
            
            df = pd.DataFrame(all_models)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_huggingface')
            except Exception as e:
                logger.warning(f"Could not save raw_huggingface: {e}")
            df = self._add_derived_features(df)

            logger.info(f"Extracted {len(df)} total HuggingFace models")
            return df

        except Exception as e:
            logger.error(f"HuggingFace extraction unexpected error; continuing with empty dataset: {e}", exc_info=True)
            return pd.DataFrame()
    
    def _search_models(self, model_type: str, start_date: datetime, 
                      end_date: datetime) -> List[Dict]:
        """Search for models of a specific type"""
        
        models = []
        
        try:
            # Build params - FIXED: Make date filtering optional
            params = {
                'pipeline_tag': model_type,
                'sort': 'lastModified',
                'direction': -1,
                'limit': 100  # FIXED: Increased from 50
            }
            
            # Only add search query if configured
            if self.search_query:
                params['search'] = self.search_query
            
            logger.debug(f"Requesting HuggingFace API: {self.base_url}/models with params: {params}")
            
            response = requests.get(f"{self.base_url}/models", params=params, timeout=30)
            
            logger.debug(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                items = data if isinstance(data, list) else data.get('models', [])
                
                logger.info(f"API returned {len(items)} models for type '{model_type}'")
                
                for model in items:
                    try:
                        # Parse last modified date
                        last_modified = model.get('lastModified') or model.get('lastModifiedAt') or ''
                        model_date = pd.to_datetime(last_modified, errors='coerce')
                        
                        # FIXED: Make date filtering more lenient and handle timezone
                        should_skip = False
                        if not pd.isna(model_date):
                            # Convert to timezone-aware if needed
                            if model_date.tzinfo is None:
                                model_date = model_date.replace(tzinfo=timezone.utc)
                            
                            if model_date < start_date or model_date > end_date:
                                should_skip = True
                        # If date is missing, still include the model
                        
                        if should_skip:
                            continue
                        
                        model_data = {
                            'id': model.get('id', ''),
                            'name': model.get('id', ''),
                            'gated': model.get('gated', False),
                            'inference': model.get('inference', ''),
                            'last_modified': last_modified,
                            'likes': model.get('likes', 0),
                            'private': model.get('private', False),
                            'downloads': model.get('downloads', 0),
                            'tags': model.get('tags', []),
                            'pipeline_tag': model.get('pipeline_tag', ''),
                            'library_name': model.get('library_name', ''),
                            'model_type': model_type,
                            'author': model.get('author', ''),
                            'created_at': model.get('createdAt', ''),
                            'description': model.get('description', ''),
                            'mask_token': model.get('mask_token', ''),
                            'sha': model.get('sha', '')
                        }
                        models.append(model_data)
                        
                    except Exception as e:
                        logger.warning(f"Error parsing HuggingFace model: {e}")
                        continue
                
                logger.info(f"After date filtering: {len(models)} models remain for type '{model_type}'")
                        
            else:
                logger.warning(f"HuggingFace API returned status {response.status_code} for type '{model_type}'")
                
        except Exception as e:
            logger.error(f"Error searching HuggingFace models of type '{model_type}': {e}", exc_info=True)
        
        return models
    
    def _search_general_models(self, start_date: datetime, 
                              end_date: datetime) -> List[Dict]:
        """Search for general AI models"""
        
        models = []
        
        try:
            # FIXED: Simplified search terms
            params = {
                'sort': 'downloads',
                'direction': -1,
                'limit': 50  # Increased limit
            }
            
            logger.debug(f"Requesting general AI models with params: {params}")
            
            response = requests.get(f"{self.base_url}/models", params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                items = data if isinstance(data, list) else data.get('models', [])
                
                logger.info(f"API returned {len(items)} general models")
                
                for model in items:
                    try:
                        # FIXED: Don't filter by date for popular models
                        model_data = {
                            'id': model.get('id', ''),
                            'name': model.get('id', ''),
                            'downloads': model.get('downloads', 0),
                            'likes': model.get('likes', 0),
                            'last_modified': model.get('lastModified', ''),
                            'tags': model.get('tags', []),
                            'pipeline_tag': model.get('pipeline_tag', ''),
                            'library_name': model.get('library_name', ''),
                            'model_type': 'general_ai',
                            'author': model.get('author', ''),
                            'description': model.get('description', ''),
                            'private': model.get('private', False),
                            'gated': model.get('gated', False),
                            'created_at': model.get('createdAt', '')
                        }
                        models.append(model_data)
                        
                    except Exception as e:
                        logger.warning(f"Error parsing general AI model: {e}")
                        continue
            else:
                logger.warning(f"HuggingFace API returned status {response.status_code} for general models")
                        
        except Exception as e:
            logger.error(f"Error searching general AI models: {e}", exc_info=True)
        
        return models
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine name, description, and tags
        df['full_text'] = (df['name'].fillna('') + ' ' + 
                          df['description'].fillna('') + ' ' + 
                          df['tags'].astype(str))
        df['text_length'] = df['full_text'].str.len()
        
        # Parse dates
        df['last_modified_date'] = pd.to_datetime(df['last_modified'], errors='coerce')
        df['created_date'] = pd.to_datetime(df['created_at'], errors='coerce')
        
        # Calculate model metrics
        df['engagement_score'] = (df['downloads'] + df['likes'] * 10) / 1000
        df['popularity_rank'] = df['downloads'].rank(ascending=False)
        
        # AI keyword analysis - FIXED: Remove 'case' parameter for pandas compatibility
        ai_keywords = [
            'gpt', 'bert', 'transformer', 'neural', 'deep learning', 
            'language model', 'computer vision', 'diffusion', 'stable'
        ]
        
        df['ai_keyword_count'] = 0
        for keyword in ai_keywords:
            # Use str.lower() first, then count (compatible with all pandas versions)
            df['ai_keyword_count'] += df['full_text'].str.lower().str.count(keyword.lower())
        
        # Model type analysis
        df['is_text_model'] = df['pipeline_tag'].str.contains('text', na=False).astype(int)
        df['is_image_model'] = df['pipeline_tag'].str.contains('image', na=False).astype(int)
        df['is_multimodal'] = df['tags'].str.contains('multimodal', na=False).astype(int)
        
        # Community metrics
        df['community_score'] = (df['likes'] - df.get('private', 0) * 100) / (df['downloads'] + 1)
        df['is_trending'] = (df['downloads'] > df['downloads'].quantile(0.9)).astype(int)
        
        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for HuggingFace data"""
        return [
            'id', 'name', 'downloads', 'likes', 'last_modified', 
            'tags', 'pipeline_tag', 'author', 'description'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'name': 'string',
            'downloads': 'numeric',
            'likes': 'numeric',
            'last_modified': 'string',
            'tags': 'string',
            'pipeline_tag': 'string',
            'author': 'string',
            'description': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'last_modified': 'date',
            'name': 'model_name',
            'downloads': 'engagement_score',
            'author': 'source_author',
            'description': 'text_content',
            'pipeline_tag': 'model_category'
            }
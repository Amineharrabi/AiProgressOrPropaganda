"""
Data source registry for managing all data source instances
"""

import logging
from typing import Dict, List, Any, Optional, Type
from datetime import datetime
import importlib
import os

from .base import BaseDataSource, DataSourceError
from .yahoo_finance import YahooFinanceConnector
from .reddit import RedditConnector
from .hackernews import HackerNewsConnector
from .gdelt import GdeltConnector
from .arxiv import ArxivConnector
from .huggingface import HuggingFaceConnector
from .github import GitHubConnector
from .google_news import GoogleNewsConnector
from .semantic_scholar import SemanticScholarConnector

logger = logging.getLogger(__name__)

class DataSourceRegistry:
    """Registry for managing data source instances"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the registry"""
        self.config_path = config_path
        self.sources: Dict[str, BaseDataSource] = {}
        self.source_classes: Dict[str, Type[BaseDataSource]] = {}
        self._load_source_classes()
        
    def _load_source_classes(self):
        """Load all available data source classes"""
        # Register built-in data sources
        self.source_classes = {
            'gdelt': GdeltConnector,
            'semantic_scholar': SemanticScholarConnector,
            'yahoo_finance': YahooFinanceConnector,
            'reddit': RedditConnector,
            'hackernews': HackerNewsConnector,
            'arxiv': ArxivConnector,
            'huggingface': HuggingFaceConnector,
            'github': GitHubConnector,
            'google_news': GoogleNewsConnector,
        }
        
        logger.info(f"Loaded {len(self.source_classes)} data source classes")
        
    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            import yaml
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                
            if 'data_sources' not in config:
                logger.warning("No data_sources section found in config")
                return {}
                
            return config['data_sources']
            
        except FileNotFoundError:
            logger.warning(f"Config file not found: {self.config_path}")
            return {}
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return {}
    
    def register_source(self, source_type: str, source_class: Type[BaseDataSource]):
        """Register a new data source class"""
        self.source_classes[source_type] = source_class
        logger.info(f"Registered data source class: {source_type}")
    
    def create_source(self, source_type: str, config: Dict[str, Any]) -> BaseDataSource:
        """Create a data source instance"""
        if source_type not in self.source_classes:
            raise DataSourceError(f"Unknown data source type: {source_type}")
        
        source_class = self.source_classes[source_type]
        source = source_class(config)
        logger.info(f"Created data source: {source_type}")
        return source
    
    def initialize_all_sources(self) -> List[str]:
        """Initialize all enabled data sources from configuration"""
        config = self.load_configuration()
        created_sources = []
        
        for source_type, source_config in config.items():
            if not source_config.get('enabled', False):
                logger.info(f"Skipping disabled source: {source_type}")
                continue
                
            try:
                source = self.create_source(source_type, source_config)
                self.sources[source_type] = source
                created_sources.append(source_type)
                logger.info(f"Initialized data source: {source_type}")
                
            except Exception as e:
                logger.error(f"Failed to initialize {source_type}: {e}")
                continue
                
        return created_sources
    
    def get_source(self, source_type: str) -> Optional[BaseDataSource]:
        """Get a specific data source instance"""
        return self.sources.get(source_type)
    
    def get_all_sources(self) -> Dict[str, BaseDataSource]:
        """Get all registered data sources"""
        return self.sources.copy()
    
    def get_source_types(self) -> List[str]:
        """Get list of available source types"""
        return list(self.source_classes.keys())
    
    def get_registered_sources(self) -> List[str]:
        """Get list of registered source types"""
        return list(self.sources.keys())
    
    def health_check_all(self) -> Dict[str, Dict[str, Any]]:
        """Perform health check on all data sources"""
        results = {}
        
        for source_type, source in self.sources.items():
            try:
                result = source.health_check()
                results[source_type] = result
                logger.debug(f"Health check for {source_type}: {result['status']}")
                
            except Exception as e:
                results[source_type] = {
                    'status': 'error',
                    'error': str(e),
                    'last_check': datetime.now().isoformat()
                }
                logger.error(f"Health check failed for {source_type}: {e}")
                
        return results
    
    def extract_from_all(self, start_date: Optional[datetime] = None, 
                        end_date: Optional[datetime] = None,
                        **kwargs) -> Dict[str, Any]:
        """Extract data from all sources"""
        import pandas as pd
        results = {}
        
        for source_type, source in self.sources.items():
            try:
                logger.info(f"Extracting data from {source_type}")
                data = source.extract(start_date, end_date, **kwargs)
                results[source_type] = data
                logger.info(f"Extracted {len(data)} records from {source_type}")
                
            except Exception as e:
                logger.error(f"Failed to extract from {source_type}: {e}")
                results[source_type] = pd.DataFrame()  # Empty DataFrame on error
                
        return results
    
    def get_source_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all data sources"""
        status = {}
        
        for source_type, source in self.sources.items():
            try:
                status[source_type] = source.get_pipeline_status()
            except Exception as e:
                status[source_type] = {
                    'error': str(e),
                    'status': 'error'
                }
                
        return status
    
    def cleanup_all(self):
        """Cleanup all data sources"""
        for source_type, source in self.sources.items():
            try:
                source.cleanup()
                logger.info(f"Cleaned up {source_type}")
            except Exception as e:
                logger.error(f"Error cleaning up {source_type}: {e}")
                
    def get_configuration_summary(self) -> Dict[str, Any]:
        """Get summary of current configuration"""
        config = self.load_configuration()
        
        summary = {
            'total_configured': len(config),
            'enabled_sources': 0,
            'disabled_sources': 0,
            'available_classes': len(self.source_classes),
            'registered_sources': len(self.sources)
        }
        
        for source_type, source_config in config.items():
            if source_config.get('enabled', False):
                summary['enabled_sources'] += 1
            else:
                summary['disabled_sources'] += 1
                
        return summary
    
    def __enter__(self):
        """Context manager entry"""
        self.initialize_all_sources()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup_all()

# Global registry instance
registry = DataSourceRegistry()

def get_registry() -> DataSourceRegistry:
    """Get the global registry instance"""
    return registry

def list_available_sources() -> List[str]:
    """List all available data source types"""
    return registry.get_source_types()

def get_data_source(source_type: str) -> Optional[BaseDataSource]:
    """Get a specific data source from the registry"""
    return registry.get_source(source_type)

def create_data_source(source_type: str, config: Dict[str, Any]) -> BaseDataSource:
    """Create a new data source instance"""
    return registry.create_source(source_type, config)
"""
Database initialization script for AI Hype Detection System
"""

import os
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

import pandas as pd

from src.database.connection import DatabaseManager

logger = logging.getLogger(__name__)

class DatabaseInitializer:
    """Handles database initialization and sample data loading"""

    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize database initializer

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager

    def initialize_database(self) -> bool:
        """
        Initialize the complete database schema and load reference data

        Returns:
            True if initialization successful
        """
        try:
            logger.info("Starting database initialization")

            # Create schema
            if not self._create_schema():
                logger.error("Failed to create database schema")
                return False

            # Load dimension data
            if not self._load_dimension_data():
                logger.error("Failed to load dimension data")
                return False

            logger.info("Database initialization completed successfully")
            return True

        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            return False

    def _create_schema(self) -> bool:
        """Create database schema from SQL file"""
        try:
            schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')

            if not os.path.exists(schema_path):
                logger.error(f"Schema file not found: {schema_path}")
                return False

            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()

            # Split into individual statements and execute
            statements = [stmt.strip() for stmt in schema_sql.split(';') if stmt.strip()]

            with self.db_manager.get_connection() as conn:
                # Postgres: 'conn' is a SQLAlchemy Engine (use begin() and text())
                from sqlalchemy import text as _sql_text
                try:
                    with conn.begin() as c:
                        for statement in statements:
                            if statement:
                                try:
                                    c.execute(_sql_text(statement))
                                except Exception as e:
                                    # Ignore "already exists" errors, but log others
                                    if "already exists" not in str(e).lower():
                                        logger.warning(f"Statement execution warning: {e}")
                                    continue
                except Exception as e:
                    logger.warning(f"Schema execution (PG) encountered warnings/errors: {e}")

            logger.info("Database schema created successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to create schema: {e}")
            return False

    def _load_dimension_data(self) -> bool:
        """Load reference dimension data"""
        try:
            # Load time dimension
            if not self._load_time_dimension():
                return False

            # Load entity dimension
            if not self._load_entity_dimension():
                return False

            # Load source dimension
            if not self._load_source_dimension():
                return False

            logger.info("Dimension data loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load dimension data: {e}")
            return False

    def _load_time_dimension(self) -> bool:
        """Load time dimension with dates for the next 5 years"""
        try:
            logger.info("Loading time dimension")

            # Generate dates from 2020 to 2028
            start_date = datetime(2020, 1, 1)
            end_date = datetime(2028, 12, 31)
            current_date = start_date

            time_records = []

            while current_date <= end_date:
                time_id = int(current_date.timestamp())
                is_business_day = current_date.weekday() < 5  # Monday-Friday

                time_records.append({
                    'time_id': time_id,
                    'date': current_date.date(),
                    'week': current_date.isocalendar()[1],
                    'month': current_date.month,
                    'year': current_date.year,
                    'unix_timestamp': int(current_date.timestamp()),
                    'is_business_day': is_business_day,
                    'quarter': (current_date.month - 1) // 3 + 1,
                    'day_of_week': current_date.weekday(),
                    'created_timestamp': datetime.now()
                })

                current_date += timedelta(days=1)

            # Check if table exists and has data
            if self.db_manager.table_exists('dim_time'):
                # Check if it's empty
                count_query = "SELECT COUNT(*) as count FROM dim_time"
                result = self.db_manager.execute_query(count_query)
                if result['count'].iloc[0] > 0:
                    logger.info("Time dimension already populated, skipping")
                    return True

            # Insert time data
            time_df = pd.DataFrame(time_records)
            self.db_manager.insert_dataframe(time_df, 'dim_time', mode='overwrite')

            logger.info(f"Loaded {len(time_records)} time dimension records")
            return True

        except Exception as e:
            logger.error(f"Failed to load time dimension: {e}")
            return False

    def _load_entity_dimension(self) -> bool:
        """Load entity dimension with AI-related entities"""
        try:
            logger.info("Loading entity dimension")

            entities = [
                {
                    'entity_id': 1,
                    'entity_type': 'technology',
                    'ticker': None,
                    'name': 'Artificial Intelligence',
                    'industry': 'Technology',
                    'tags': '["AI", "ML", "automation", "intelligence"]',
                    'description': 'General AI technologies and applications',
                    'founded_year': None,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 2,
                    'entity_type': 'company',
                    'ticker': 'NVDA',
                    'name': 'NVIDIA Corporation',
                    'industry': 'Semiconductors',
                    'tags': '["GPU", "AI", "deep learning", "chip"]',
                    'description': 'Leading GPU manufacturer powering AI workloads',
                    'founded_year': 1993,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 3,
                    'entity_type': 'company',
                    'ticker': 'GOOGL',
                    'name': 'Alphabet Inc.',
                    'industry': 'Technology',
                    'tags': '["search", "AI", "cloud", "advertising"]',
                    'description': 'Technology conglomerate with major AI initiatives',
                    'founded_year': 1998,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 4,
                    'entity_type': 'company',
                    'ticker': 'MSFT',
                    'name': 'Microsoft Corporation',
                    'industry': 'Software',
                    'tags': '["cloud", "AI", "enterprise", "productivity"]',
                    'description': 'Software giant with Azure AI and OpenAI partnership',
                    'founded_year': 1975,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 5,
                    'entity_type': 'platform',
                    'ticker': None,
                    'name': 'ChatGPT/OpenAI',
                    'industry': 'AI',
                    'tags': '["LLM", "chatbot", "GPT", "OpenAI"]',
                    'description': 'Popular AI chatbot and language model platform',
                    'founded_year': 2015,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                }
            ]

            # Extend entities to cover more key companies and platforms referenced in data
            entities.extend([
                {
                    'entity_id': 6,
                    'entity_type': 'company',
                    'ticker': 'META',
                    'name': 'Meta Platforms, Inc.',
                    'industry': 'Technology',
                    'tags': '["facebook", "meta", "ai", "llm"]',
                    'description': 'Social and AI technology company formerly Facebook',
                    'founded_year': 2004,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 7,
                    'entity_type': 'company',
                    'ticker': 'AAPL',
                    'name': 'Apple Inc.',
                    'industry': 'Technology',
                    'tags': '["devices", "silicon", "ml"]',
                    'description': 'Consumer electronics and silicon with ML capabilities',
                    'founded_year': 1976,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 8,
                    'entity_type': 'company',
                    'ticker': 'AMZN',
                    'name': 'Amazon.com, Inc.',
                    'industry': 'Technology',
                    'tags': '["aws", "cloud", "ai"]',
                    'description': 'Cloud and AI services through AWS',
                    'founded_year': 1994,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 9,
                    'entity_type': 'company',
                    'ticker': 'TSLA',
                    'name': 'Tesla, Inc.',
                    'industry': 'Automotive',
                    'tags': '["autopilot", "ai", "robotics"]',
                    'description': 'AI-driven automotive and robotics initiatives',
                    'founded_year': 2003,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 10,
                    'entity_type': 'company',
                    'ticker': None,
                    'name': 'Anthropic',
                    'industry': 'AI',
                    'tags': '["claude", "llm", "safety"]',
                    'description': 'AI company focused on LLMs and safety research',
                    'founded_year': 2021,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 11,
                    'entity_type': 'company',
                    'ticker': None,
                    'name': 'Stability AI',
                    'industry': 'AI',
                    'tags': '["stable diffusion", "generative", "vision"]',
                    'description': 'Generative AI research company',
                    'founded_year': 2019,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 12,
                    'entity_type': 'platform',
                    'ticker': None,
                    'name': 'Hugging Face Platform',
                    'industry': 'AI',
                    'tags': '["model hub", "datasets", "transformers"]',
                    'description': 'Community platform for ML models and datasets',
                    'founded_year': 2016,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 13,
                    'entity_type': 'company',
                    'ticker': 'IBM',
                    'name': 'International Business Machines',
                    'industry': 'Technology',
                    'tags': '["watsonx", "cloud", "ai"]',
                    'description': 'Enterprise AI and hybrid cloud company',
                    'founded_year': 1911,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 14,
                    'entity_type': 'company',
                    'ticker': 'ORCL',
                    'name': 'Oracle Corporation',
                    'industry': 'Software',
                    'tags': '["database", "cloud", "ai"]',
                    'description': 'Enterprise databases and cloud services with AI features',
                    'founded_year': 1977,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 15,
                    'entity_type': 'company',
                    'ticker': 'SNOW',
                    'name': 'Snowflake Inc.',
                    'industry': 'Software',
                    'tags': '["data cloud", "ml", "ai"]',
                    'description': 'Cloud data platform with ML/AI workloads',
                    'founded_year': 2012,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 16,
                    'entity_type': 'company',
                    'ticker': 'AMD',
                    'name': 'Advanced Micro Devices, Inc.',
                    'industry': 'Semiconductors',
                    'tags': '["gpu", "cpu", "ai"]',
                    'description': 'Semiconductor company for CPUs and GPUs used in AI',
                    'founded_year': 1969,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 17,
                    'entity_type': 'company',
                    'ticker': 'INTC',
                    'name': 'Intel Corporation',
                    'industry': 'Semiconductors',
                    'tags': '["cpu", "gaudi", "ai"]',
                    'description': 'Semiconductor company with AI accelerators',
                    'founded_year': 1968,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 18,
                    'entity_type': 'company',
                    'ticker': 'AVGO',
                    'name': 'Broadcom Inc.',
                    'industry': 'Semiconductors',
                    'tags': '["networking", "accelerators", "ai"]',
                    'description': 'Semiconductor and infrastructure software firm',
                    'founded_year': 1961,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 19,
                    'entity_type': 'company',
                    'ticker': 'TSM',
                    'name': 'Taiwan Semiconductor Manufacturing Company',
                    'industry': 'Semiconductors',
                    'tags': '["foundry", "advanced nodes", "ai"]',
                    'description': 'Leading advanced semiconductor foundry',
                    'founded_year': 1987,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 20,
                    'entity_type': 'company',
                    'ticker': 'ASML',
                    'name': 'ASML Holding N.V.',
                    'industry': 'Semiconductor Equipment',
                    'tags': '["lithography", "euV", "ai"]',
                    'description': 'EUV lithography systems enabling advanced chips',
                    'founded_year': 1984,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 21,
                    'entity_type': 'company',
                    'ticker': 'QCOM',
                    'name': 'Qualcomm Incorporated',
                    'industry': 'Semiconductors',
                    'tags': '["edge ai", "mobile", "chipsets"]',
                    'description': 'Edge AI and mobile chipsets',
                    'founded_year': 1985,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 22,
                    'entity_type': 'company',
                    'ticker': 'ARM',
                    'name': 'Arm Holdings plc',
                    'industry': 'Semiconductors',
                    'tags': '["ip", "cpu", "edge ai"]',
                    'description': 'CPU IP widely used in edge/AI devices',
                    'founded_year': 1990,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 23,
                    'entity_type': 'company',
                    'ticker': 'MU',
                    'name': 'Micron Technology, Inc.',
                    'industry': 'Semiconductors',
                    'tags': '["memory", "HBM", "ai"]',
                    'description': 'Memory supplier for AI workloads',
                    'founded_year': 1978,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 24,
                    'entity_type': 'company',
                    'ticker': 'SMCI',
                    'name': 'Super Micro Computer, Inc.',
                    'industry': 'Hardware',
                    'tags': '["servers", "gpu systems", "ai"]',
                    'description': 'Server manufacturer for AI infrastructure',
                    'founded_year': 1993,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 25,
                    'entity_type': 'company',
                    'ticker': 'SAP',
                    'name': 'SAP SE',
                    'industry': 'Software',
                    'tags': '["enterprise", "ai", "erp"]',
                    'description': 'Enterprise applications with AI features',
                    'founded_year': 1972,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 26,
                    'entity_type': 'company',
                    'ticker': 'NOW',
                    'name': 'ServiceNow, Inc.',
                    'industry': 'Software',
                    'tags': '["workflow", "genai", "enterprise"]',
                    'description': 'Workflow automation with GenAI',
                    'founded_year': 2004,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 27,
                    'entity_type': 'company',
                    'ticker': 'CRM',
                    'name': 'Salesforce, Inc.',
                    'industry': 'Software',
                    'tags': '["ai crm", "einstein", "genai"]',
                    'description': 'AI-enabled CRM and analytics',
                    'founded_year': 1999,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 28,
                    'entity_type': 'company',
                    'ticker': 'ADBE',
                    'name': 'Adobe Inc.',
                    'industry': 'Software',
                    'tags': '["firefly", "genai", "creative"]',
                    'description': 'Creative cloud with GenAI features',
                    'founded_year': 1982,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 29,
                    'entity_type': 'company',
                    'ticker': None,
                    'name': 'Databricks',
                    'industry': 'Software',
                    'tags': '["lakehouse", "mlops", "ai"]',
                    'description': 'Data lakehouse and ML/AI platform',
                    'founded_year': 2013,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 30,
                    'entity_type': 'platform',
                    'ticker': None,
                    'name': 'PyTorch',
                    'industry': 'AI',
                    'tags': '["framework", "dl", "meta"]',
                    'description': 'Deep learning framework',
                    'founded_year': 2016,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 31,
                    'entity_type': 'platform',
                    'ticker': None,
                    'name': 'TensorFlow',
                    'industry': 'AI',
                    'tags': '["framework", "dl", "google"]',
                    'description': 'Deep learning framework by Google',
                    'founded_year': 2015,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 32,
                    'entity_type': 'technology',
                    'ticker': None,
                    'name': 'Large Language Models',
                    'industry': 'AI',
                    'tags': '["llm", "nlp", "transformers"]',
                    'description': 'General LLM technology',
                    'founded_year': None,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 33,
                    'entity_type': 'technology',
                    'ticker': None,
                    'name': 'Generative AI',
                    'industry': 'AI',
                    'tags': '["genai", "diffusion", "generation"]',
                    'description': 'Generative AI techniques and apps',
                    'founded_year': None,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 34,
                    'entity_type': 'technology',
                    'ticker': None,
                    'name': 'Computer Vision',
                    'industry': 'AI',
                    'tags': '["vision", "cv", "image"]',
                    'description': 'Computer vision tasks and models',
                    'founded_year': None,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 35,
                    'entity_type': 'technology',
                    'ticker': None,
                    'name': 'Reinforcement Learning',
                    'industry': 'AI',
                    'tags': '["rl", "control", "decision"]',
                    'description': 'Reinforcement learning techniques',
                    'founded_year': None,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 36,
                    'entity_type': 'company',
                    'ticker': 'PLTR',
                    'name': 'Palantir Technologies Inc.',
                    'industry': 'Software',
                    'tags': '["analytics", "defense", "ai"]',
                    'description': 'Data analytics and AI platforms for enterprises and defense',
                    'founded_year': 2003,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 37,
                    'entity_type': 'company',
                    'ticker': 'BIDU',
                    'name': 'Baidu, Inc.',
                    'industry': 'Technology',
                    'tags': '["erNIE", "search", "cloud", "ai"]',
                    'description': 'Chinese technology company with ERNIE LLM and AI cloud',
                    'founded_year': 2000,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'entity_id': 38,
                    'entity_type': 'company',
                    'ticker': 'AI',
                    'name': 'C3.ai, Inc.',
                    'industry': 'Software',
                    'tags': '["enterprise ai", "applications", "ml"]',
                    'description': 'Enterprise AI application platform provider',
                    'founded_year': 2009,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                }
            ])

            entity_df = pd.DataFrame(entities)
            self.db_manager.insert_dataframe(entity_df, 'dim_entity', mode='overwrite')

            logger.info(f"Loaded {len(entities)} entity dimension records")
            return True

        except Exception as e:
            logger.error(f"Failed to load entity dimension: {e}")
            return False

    def _load_source_dimension(self) -> bool:
        """Load source dimension with all data sources"""
        try:
            logger.info("Loading source dimension")

            sources = [
                {
                    'source_id': 1,
                    'source_name': 'Yahoo Finance',
                    'source_type': 'financial',
                    'api_endpoint': 'https://finance.yahoo.com',
                    'description': 'Stock market data and financial metrics',
                    'reliability_score': 0.95,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 2,
                    'source_name': 'Reddit',
                    'source_type': 'social',
                    'api_endpoint': 'https://www.reddit.com',
                    'description': 'Social media sentiment and discussions',
                    'reliability_score': 0.75,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 3,
                    'source_name': 'Hacker News',
                    'source_type': 'social',
                    'api_endpoint': 'https://news.ycombinator.com',
                    'description': 'Technology community discussions and news',
                    'reliability_score': 0.80,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 4,
                    'source_name': 'GDELT',
                    'source_type': 'news',
                    'api_endpoint': 'https://www.gdeltproject.org',
                    'description': 'Global news and event monitoring',
                    'reliability_score': 0.85,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 5,
                    'source_name': 'arXiv',
                    'source_type': 'academic',
                    'api_endpoint': 'https://arxiv.org',
                    'description': 'Academic papers and research publications',
                    'reliability_score': 0.90,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 6,
                    'source_name': 'Hugging Face',
                    'source_type': 'platform',
                    'api_endpoint': 'https://huggingface.co',
                    'description': 'Machine learning model hub and datasets',
                    'reliability_score': 0.85,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 7,
                    'source_name': 'GitHub',
                    'source_type': 'platform',
                    'api_endpoint': 'https://github.com',
                    'description': 'Code repositories and developer activity',
                    'reliability_score': 0.90,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 8,
                    'source_name': 'Google News',
                    'source_type': 'news',
                    'api_endpoint': 'https://news.google.com',
                    'description': 'Aggregated news from various sources',
                    'reliability_score': 0.80,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                },
                {
                    'source_id': 9,
                    'source_name': 'Semantic Scholar',
                    'source_type': 'academic',
                    'api_endpoint': 'https://www.semanticscholar.org',
                    'description': 'Academic paper analysis and citations',
                    'reliability_score': 0.90,
                    'is_active': True,
                    'created_timestamp': datetime.now()
                }
            ]

            source_df = pd.DataFrame(sources)
            self.db_manager.insert_dataframe(source_df, 'dim_source', mode='overwrite')

            logger.info(f"Loaded {len(sources)} source dimension records")
            return True

        except Exception as e:
            logger.error(f"Failed to load source dimension: {e}")
            return False

    def load_sample_data(self) -> bool:
        """Load sample data for testing purposes"""
        try:
            logger.info("Loading sample data")

            # Create sample hype signals
            if not self._load_sample_hype_signals():
                return False

            # Create sample reality signals
            if not self._load_sample_reality_signals():
                return False

            # Create sample indices
            if not self._load_sample_indices():
                return False

            logger.info("Sample data loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to load sample data: {e}")
            return False

    def _load_sample_hype_signals(self) -> bool:
        """Load sample hype signals data"""
        try:
            import random
            from datetime import datetime, timedelta

            # Generate sample signals for the last 30 days
            signals = []
            base_time = datetime.now() - timedelta(days=30)

            for i in range(300):  # 300 sample signals
                signal_time = base_time + timedelta(hours=random.randint(0, 720))
                time_id = int(signal_time.timestamp())

                # Randomly assign to different entities and sources
                entity_id = random.randint(1, 5)
                source_id = random.randint(1, 9)

                # Generate appropriate signal based on source
                if source_id == 1:  # Yahoo Finance
                    metric_name = random.choice(['stock_price', 'trading_volume', 'market_cap'])
                    metric_value = random.uniform(100, 1000)
                    metric_unit = 'USD'
                    signal_type = 'financial'
                elif source_id == 2:  # Reddit
                    metric_name = 'post_score'
                    metric_value = random.uniform(0, 500)
                    metric_unit = 'score'
                    signal_type = 'social_sentiment'
                elif source_id == 5:  # arXiv
                    metric_name = 'paper_citations'
                    metric_value = random.uniform(0, 100)
                    metric_unit = 'count'
                    signal_type = 'academic'
                else:
                    metric_name = 'engagement_score'
                    metric_value = random.uniform(0, 100)
                    metric_unit = 'score'
                    signal_type = 'social'

                signals.append({
                    'signal_id': i + 1,
                    'time_id': time_id,
                    'entity_id': entity_id,
                    'source_id': source_id,
                    'signal_type': signal_type,
                    'metric_name': metric_name,
                    'metric_value': metric_value,
                    'metric_unit': metric_unit,
                    'raw_text': f'Sample {signal_type} signal {i+1}',
                    'url': f'https://example.com/signal/{i+1}',
                    'language': 'en',
                    'confidence_score': random.uniform(0.7, 1.0),
                    'data_quality_score': random.uniform(0.8, 1.0),
                    'created_timestamp': signal_time,
                    'loading_timestamp': datetime.now()
                })

            signals_df = pd.DataFrame(signals)
            self.db_manager.insert_dataframe(signals_df, 'fact_hype_signals', mode='overwrite')

            logger.info(f"Loaded {len(signals)} sample hype signals")
            return True
        except Exception as e:
            logger.error(f"Failed to load sample hype signals: {e}")
            return False

    def _load_sample_reality_signals(self) -> bool:
        """Load sample reality signals data"""
        try:
            import random
            from datetime import datetime, timedelta

            # Generate sample reality signals
            signals = []
            base_time = datetime.now() - timedelta(days=30)

            for i in range(100):  # 100 sample reality signals
                signal_time = base_time + timedelta(days=random.randint(0, 30))
                time_id = int(signal_time.timestamp())

                entity_id = random.randint(1, 5)

                # Reality signals are more concrete metrics
                if entity_id == 2:  # NVIDIA
                    metric_name = random.choice(['gpu_shipments', 'revenue', 'ai_revenue_percentage'])
                    if metric_name == 'gpu_shipments':
                        metric_value = random.uniform(1000000, 2000000)
                        metric_unit = 'units'
                    elif metric_name == 'revenue':
                        metric_value = random.uniform(5000000000, 10000000000)
                        metric_unit = 'USD'
                    else:
                        metric_value = random.uniform(0.1, 0.3)
                        metric_unit = 'percentage'
                else:
                    metric_name = random.choice(['user_adoption', 'performance_metric', 'usage_hours'])
                    metric_value = random.uniform(1000, 100000)
                    metric_unit = 'count'

                signals.append({
                    'reality_signal_id': i + 1,
                    'time_id': time_id,
                    'entity_id': entity_id,
                    'metric_name': metric_name,
                    'metric_value': metric_value,
                    'metric_unit': metric_unit,
                    'provenance': 'official_data',
                    'confidence_score': random.uniform(0.9, 1.0),
                    'data_quality_score': random.uniform(0.9, 1.0),
                    'created_timestamp': signal_time
                })

            signals_df = pd.DataFrame(signals)
            self.db_manager.insert_dataframe(signals_df, 'fact_reality_signals', mode='overwrite')

            logger.info(f"Loaded {len(signals)} sample reality signals")
            return True
        except Exception as e:
            logger.error(f"Failed to load sample reality signals: {e}")
            return False

    def _load_sample_indices(self) -> bool:
        """Load sample calculated indices"""
        try:
            import random
            from datetime import datetime, timedelta

            # Generate sample index calculations
            indices = []
            base_time = datetime.now() - timedelta(days=30)

            for i in range(30):  # 30 days of index calculations
                calc_time = base_time + timedelta(days=i)
                time_id = int(calc_time.timestamp())

                entity_id = random.randint(1, 5)
                hype_index = random.uniform(20, 80)
                reality_index = random.uniform(30, 70)
                divergence = hype_index - reality_index

                # Determine alert level based on divergence
                if abs(divergence) > 30:
                    alert_level = 'critical'
                elif abs(divergence) > 15:
                    alert_level = 'warning'
                else:
                    alert_level = 'normal'

                indices.append({
                    'index_id': i + 1,
                    'time_id': time_id,
                    'entity_id': entity_id,
                    'hype_index': hype_index,
                    'reality_index': reality_index,
                    'divergence': divergence,
                    'confidence_score': random.uniform(0.8, 0.95),
                    'calculation_method': 'weighted_average',
                    'data_points_used': random.randint(10, 50),
                    'calculation_timestamp': calc_time,
                    'alert_level': alert_level
                })

            indices_df = pd.DataFrame(indices)
            self.db_manager.insert_dataframe(indices_df, 'fact_indices', mode='overwrite')

            logger.info(f"Loaded {len(indices)} sample index calculations")
            return True
        except Exception as e:
            logger.error(f"Failed to load sample indices: {e}")
            return False

            logger.info(f"Loaded {len(indices)} sample index calculations")
            return True
        except Exception as e:
            logger.error(f"Failed to load sample indices: {e}")
            return False

def main():
    """
    Initialize the Postgres schema and load core dimension/sample data.
    Safe to run multiple times; uses IF NOT EXISTS / overwrite semantics.
    """
    logging.basicConfig(level=logging.INFO)
    logger.info("Starting database initialization via init_db.main()")
    db_manager = DatabaseManager()
    initializer = DatabaseInitializer(db_manager)
    ok = initializer.initialize_database()
    if not ok:
        raise SystemExit("Database initialization failed")

if __name__ == "__main__":
    # Allow `python -m src.database.init_db` or `python src/database/init_db.py`
    main()

    def get_database_stats(self) -> Dict[str, Any]:
        """Get statistics about the initialized database"""
        return self.db_manager.get_database_stats()

    def reset_database(self) -> bool:
        """Reset the database by dropping all tables and recreating schema"""
        try:
            logger.info("Resetting database")

            # Get all table names (Postgres uses 'public' schema by default)
            schema = getattr(self.db_manager, 'pg_schema', 'public')
            table_query = f"""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = '{schema}'
            """
            tables_df = self.db_manager.execute_query(table_query)

            # Drop all tables in correct dependency order (components first, then facts, then dims)
            drop_order = [
                'fact_index_components',  # Depends on fact_indices and dims
                'fact_hype_signals',     # Depends on dims
                'fact_reality_signals',  # Depends on dims
                'fact_indices',          # Depends on dims
                'etl_audit',             # Independent
                'dim_data_quality',      # Independent
                'dim_time',              # Independent
                'dim_entity',            # Independent
                'dim_source'             # Independent
            ]

            with self.db_manager.get_connection() as conn:
                # Drop tables in dependency order (Postgres)
                from sqlalchemy import text as _sql_text
                with conn.begin() as c:
                    for table_name in drop_order:
                        try:
                            c.execute(_sql_text(f"DROP TABLE IF EXISTS {schema}.{table_name} CASCADE"))
                            logger.debug(f"Dropped table: {table_name}")
                        except Exception as e:
                            logger.warning(f"Failed to drop table {table_name}: {e}")

            # Recreate schema and load data
            return self.initialize_database()

        except Exception as e:
            logger.error(f"Database reset failed: {e}")
            return False
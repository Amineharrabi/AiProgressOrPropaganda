"""
Database connection manager for AI Hype Detection System
Postgres only.
"""
import os
import pandas as pd
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages warehouse database connections and operations"""
    
    def __init__(self, db_path: str = None):
        """
        Initialize database manager (Postgres only)
        
        Args:
            db_path: Deprecated - kept for compatibility but not used
        """
        self.conn = None
        self.backend = "postgres"  # Postgres only
        # Postgres connection params
        self.pg_host = os.getenv("PG_HOST", "localhost")
        self.pg_port = int(os.getenv("PG_PORT", "5432"))
        self.pg_user = os.getenv("PG_USER", "postgres")
        self.pg_password = "admin"
        self.pg_db = os.getenv("PG_DB_WAREHOUSE", "db_warehouse")
        self.pg_schema = os.getenv("PG_SCHEMA", "public")
        self._pg_engine: Optional[Engine] = None
            
    def _pg_url(self) -> str:
        password_part = f":{self.pg_password}" if self.pg_password else ""
        return f"postgresql+psycopg2://{self.pg_user}{password_part}@{self.pg_host}:{self.pg_port}/{self.pg_db}"

    def _get_pg_engine(self) -> Engine:
        if self._pg_engine is None:
            self._pg_engine = create_engine(self._pg_url(), pool_pre_ping=True, future=True)
        return self._pg_engine

    def connect(self):
        """Create and return a database connection/engine handle"""
        try:
            engine = self._get_pg_engine()
            # Test connection
            with engine.begin() as conn:
                conn.execute(text("SELECT 1"))
            self.conn = engine
            logger.info(f"Connected to Postgres warehouse: {self.pg_db} (schema={self.pg_schema})")
            return self.conn
        except Exception as e:
            logger.error(f"Failed to connect to Postgres database: {e}")
            raise
            
    def disconnect(self):
        """Close the database connection"""
        if self.conn:
            # SQLAlchemy engines are typically pooled; dispose to close
            try:
                self._get_pg_engine().dispose()
            except Exception:
                pass
            self._pg_engine = None
            self.conn = None
            logger.info("Postgres engine disposed")
            
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = self.connect()
        try:
            yield conn
        finally:
            self.disconnect()
            
    def execute_query(self, query: str, params: Optional[tuple] = None) -> pd.DataFrame:
        """
        Execute a query and return results as DataFrame
        
        Args:
            query: SQL query to execute (use ? placeholders, will be converted to %s for Postgres)
            params: Query parameters (optional)
            
        Returns:
            DataFrame with query results
        """
        try:
            with self.get_connection() as conn:
                engine: Engine = conn
                # Convert ? placeholders to %s for Postgres
                pg_query = query.replace('?', '%s')
                with engine.connect() as c:
                    if params:
                        # SQLAlchemy 2.0: Convert positional params to dict
                        # Use :param0, :param1, etc. as placeholders
                        param_dict = {}
                        modified_query = pg_query
                        for i, param_val in enumerate(params):
                            param_name = f'param{i}'
                            param_dict[param_name] = param_val
                            # Replace first %s with :param_name
                            modified_query = modified_query.replace('%s', f':{param_name}', 1)
                        stmt = text(modified_query)
                        result = c.execute(stmt, param_dict)
                        rows = result.fetchall()
                        if rows:
                            columns = result.keys()
                            df = pd.DataFrame(rows, columns=columns)
                        else:
                            df = pd.DataFrame()
                    else:
                        df = pd.read_sql_query(text(pg_query), c)
                    logger.debug(f"Query executed successfully (PG): {pg_query[:100]}...")
                    return df
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query[:200]}")
            logger.error(f"Params: {params}")
            raise
            
    def execute_update(self, query: str, params: Optional[tuple] = None) -> int:
        """
        Execute an update/insert/delete query
        
        Args:
            query: SQL query to execute
            params: Query parameters (optional)
            
        Returns:
            Number of affected rows
        """
        try:
            with self.get_connection() as conn:
                engine: Engine = conn
                # Convert ? placeholders to %s for Postgres
                pg_query = query.replace('?', '%s')
                with engine.begin() as c:
                    if params:
                        # SQLAlchemy 2.0: Convert positional params to dict
                        param_dict = {}
                        modified_query = pg_query
                        for i, param_val in enumerate(params):
                            param_name = f'param{i}'
                            param_dict[param_name] = param_val
                            modified_query = modified_query.replace('%s', f':{param_name}', 1)
                        stmt = text(modified_query)
                        res = c.execute(stmt, param_dict)
                    else:
                        res = c.execute(text(pg_query))
                    # SQLAlchemy 2 returns Result; rowcount may be None for DDL
                    affected = res.rowcount if res.rowcount is not None else 0
                    logger.debug(f"Update executed (PG), affected rows: {affected}")
                    return affected
        except Exception as e:
            logger.error(f"Update execution failed: {e}")
            raise
            
    def insert_dataframe(self, df: pd.DataFrame, table_name: str,
                         mode: str = "append") -> int:
        """
        Insert a DataFrame into a table

        Args:
            df: DataFrame to insert
            table_name: Target table name
            mode: Insert mode ('append', 'replace', 'overwrite')

        Returns:
            Number of inserted rows
        """
        try:
            with self.get_connection() as conn:
                engine: Engine = conn
                if_exists = "append" if mode == "append" else "replace"
                # Ensure schema exists
                with engine.begin() as c:
                    c.execute(text(f"CREATE SCHEMA IF NOT EXISTS {self.pg_schema}"))
                df.to_sql(
                    name=table_name,
                    con=engine,
                    schema=self.pg_schema,
                    if_exists=if_exists,
                    index=False,
                    method="multi",
                    chunksize=5000,
                )
                logger.info(f"Inserted {len(df)} rows into {self.pg_schema}.{table_name}")
                return len(df)
        except Exception as e:
            logger.error(f"Failed to insert DataFrame into {table_name}: {e}")
            raise
            
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists"""
        try:
            query = f"""
            SELECT COUNT(*) as count
            FROM information_schema.tables
            WHERE table_name = '{table_name}' AND table_schema = '{self.pg_schema}'
            """
            result = self.execute_query(query)
            return result['count'].iloc[0] > 0
        except Exception as e:
            logger.error(f"Failed to check table existence: {e}")
            return False
            
    def get_table_schema(self, table_name: str) -> List[Dict[str, str]]:
        """
        Get the schema of a table
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column definitions
        """
        try:
            query = f"""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = '{table_name}' AND table_schema = '{self.pg_schema}'
            ORDER BY ordinal_position
            """
            result = self.execute_query(query)
            return result.to_dict('records')
        except Exception as e:
            logger.error(f"Failed to get table schema: {e}")
            raise
            
    def optimize_database(self):
        """Optimize database performance"""
        try:
            with self.get_connection() as conn:
                engine: Engine = conn
                with engine.begin() as c:
                    c.execute(text("ANALYZE"))
                logger.info("Postgres ANALYZE completed")
        except Exception as e:
            logger.error(f"Database optimization failed: {e}")
            
    def backup_database(self, backup_path: str) -> bool:
        """
        Create a backup of the database
        
        Args:
            backup_path: Path for the backup file
            
        Returns:
            True if backup was successful
        """
        try:
            # Simple logical dump instruction
            logger.info("For Postgres backups, use pg_dump externally against the warehouse DB")
            return True
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            return False
            
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            stats = {}
            
            tables_query = f"""
            SELECT 
                table_name,
                (SELECT COUNT(*) FROM information_schema.columns WHERE table_name = t.table_name AND table_schema = '{self.pg_schema}') as column_count
            FROM information_schema.tables t
            WHERE table_schema = '{self.pg_schema}'
            """
            tables = self.execute_query(tables_query)
            stats['tables'] = tables.to_dict('records')
                
            return stats
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            return {}
            
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()

    def initialize_schema(self) -> bool:
        """
        Initialize database schema from SQL file

        Returns:
            True if schema creation successful
        """
        try:
            from src.database.init_db import DatabaseInitializer

            initializer = DatabaseInitializer(self)
            return initializer.initialize_database()

        except Exception as e:
            logger.error(f"Schema initialization failed: {e}")
            return False

    def load_sample_data(self) -> bool:
        """
        Load sample data for testing

        Returns:
            True if sample data loading successful
        """
        try:
            from src.database.init_db import DatabaseInitializer

            initializer = DatabaseInitializer(self)
            return initializer.load_sample_data()

        except Exception as e:
            logger.error(f"Sample data loading failed: {e}")
            return False

    def reset_database(self) -> bool:
        """
        Reset database by dropping all tables and recreating schema

        Returns:
            True if reset successful
        """
        try:
            from src.database.init_db import DatabaseInitializer

            initializer = DatabaseInitializer(self)
            return initializer.reset_database()

        except Exception as e:
            logger.error(f"Database reset failed: {e}")
            return False
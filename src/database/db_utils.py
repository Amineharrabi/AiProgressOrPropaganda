"""
PostgreSQL DatabaseLoader for raw data lake writes using SQLAlchemy (psycopg2).
"""

import os
import logging
from typing import Optional

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


class DatabaseLoader:
    """
    Reusable Postgres loader for saving raw DataFrames to the data lake.
    Connection parameters are read from environment variables.
    """

    def __init__(self):
        self.default_host = os.getenv("PG_HOST", "localhost")
        self.default_port = int(os.getenv("PG_PORT", "5432"))
        self.default_user = os.getenv("PG_USER", "postgres")
        self.default_password = "admin"
		
        self.default_schema = os.getenv("PG_SCHEMA", "public")

        # Optional separate DB names for raw and warehouse
        self.raw_db_name = os.getenv("PG_DB_RAW", "db_raw")
        self.warehouse_db_name = os.getenv("PG_DB_WAREHOUSE", "db_warehouse")

    def _build_connection_url(self, db_name: str) -> str:
        password_part = f":{self.default_password}" if self.default_password else ""
        return (
            f"postgresql+psycopg2://{self.default_user}{password_part}"
            f"@{self.default_host}:{self.default_port}/{db_name}"
        )

    def get_engine(self, db_name: Optional[str] = None) -> Engine:
        """
        Return a SQLAlchemy Engine for the given database.
        Defaults to the raw database when not provided.
        """
        target_db = db_name or self.raw_db_name
        url = self._build_connection_url(target_db)
        return create_engine(url, pool_pre_ping=True, future=True)

    def save_to_db(
        self,
        df: pd.DataFrame,
        table_name: str,
        db_name: Optional[str] = None,
        if_exists: str = "append",
        schema: Optional[str] = None,
        chunk_size: Optional[int] = 5000,
    ) -> int:
        if df is None or df.empty:
            logger.warning(f"No data to save for table {table_name}")
            return 0
        
        target_schema = schema or self.default_schema
        
        # Build connection URL with encoding parameters
        target_db = db_name or self.raw_db_name
        url = self._build_connection_url(target_db) + "?client_encoding=utf8"
        engine = create_engine(url, pool_pre_ping=True, future=True)
        
        df_to_save = df.copy()
        
        try:
            with engine.begin() as conn:
                # Explicitly set encoding for this connection
                conn.execute(text("SET CLIENT_ENCODING TO 'UTF8'"))
                conn.execute(text("SET bytea_output TO 'escape'"))
                
                # Ensure schema exists
                conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {target_schema}"))
                
                df_to_save.to_sql(
                    name=table_name,
                    con=conn,
                    if_exists=if_exists,
                    index=False,
                    schema=target_schema,
                    chunksize=chunk_size,
                    method="multi",
                )
            
            logger.info(
                f"Saved {len(df_to_save)} rows to {target_schema}.{table_name} "
                f"in {db_name or self.raw_db_name}"
            )
            
            # Update schema file for db_raw only
            try:
                if (db_name or self.raw_db_name) == self.raw_db_name:
                    self._append_schema_ddl(df_to_save, table_name, target_schema)
            except Exception as schema_err:
                logger.warning(f"Could not append to schema_raw.sql: {schema_err}")
            
            return len(df_to_save)
            
        except Exception as e:
            logger.error(f"Failed to save data to {table_name}: {str(e)}", exc_info=True)
            return 0

    def _append_schema_ddl(self, df: pd.DataFrame, table_name: str, schema: str):
        """
        Generate and append CREATE TABLE DDL for the raw schema file based on DataFrame dtypes.
        Idempotent for multiple runs per table (skips if table already present in file).
        """
        schema_path = os.path.join(os.path.dirname(__file__), "schema_raw.sql")
        create_stmt = self._generate_create_table_sql(df, table_name, schema)

        # If file exists and already contains this table, skip
        if os.path.exists(schema_path):
            with open(schema_path, "r", encoding="utf-8") as f:
                content = f.read()
                needle = f"CREATE TABLE IF NOT EXISTS {schema}.{table_name}"
                if needle in content:
                    return

        with open(schema_path, "a", encoding="utf-8") as f:
            f.write(create_stmt + "\n\n")

    def _generate_create_table_sql(self, df: pd.DataFrame, table_name: str, schema: str) -> str:
        col_defs = []
        for col_name, dtype in df.dtypes.items():
            sql_type = self._map_dtype_to_sql(dtype)
            safe_col = self._quote_ident(col_name)
            col_defs.append(f"    {safe_col} {sql_type}")

        cols_sql = ",\n".join(col_defs)
        return f"CREATE TABLE IF NOT EXISTS {schema}.{table_name} (\n{cols_sql}\n);"

    def _map_dtype_to_sql(self, dtype) -> str:
        str_dtype = str(dtype)
        if "int" in str_dtype:
            return "BIGINT"
        if "float" in str_dtype:
            return "DOUBLE PRECISION"
        if "bool" in str_dtype:
            return "BOOLEAN"
        if "datetime64" in str_dtype or "datetime" in str_dtype or "datetimetz" in str_dtype:
            return "TIMESTAMP"
        if "timedelta" in str_dtype:
            return "INTERVAL"
        # Default for object, category, mixed, unknown
        return "TEXT"

    def _quote_ident(self, name: str) -> str:
        # Very light quoting to handle mixed-case or reserved words
        if not name:
            return '"column"'
        if not name.isidentifier() or not name.islower():
            return f'"{name}"'
        return name

"""
Base data source class for all data connectors
"""

import json
import logging
import os
import time
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pandas.api.types import (
    is_categorical_dtype,
    is_object_dtype,
    is_string_dtype,
)
import requests
import yaml

from src.database.db_utils import DatabaseLoader


logger = logging.getLogger(__name__)


class BaseDataSource(ABC):
    """Abstract base class for all data sources"""

    def __init__(self, config: Dict[str, Any]):
        """Initialize the data source"""
        self.config = config
        self.source_name = config.get("source_name", "Unknown")
        self.source_type = config.get("source_type", "unknown")
        self.api_endpoint = config.get("api_endpoint", "")
        self.rate_limit = config.get("rate_limit_per_hour", 1000)
        self.is_active = config.get("enabled", True)
        self.timeout = config.get("timeout", 30)
        self.max_retries = config.get("max_retries", 3)
        self.retry_delay = config.get("retry_delay", 60)

        # Rate limiting
        self._last_request_time = 0
        self._request_times: List[float] = []

        # Raw data lake loader (Postgres)
        self._raw_loader = DatabaseLoader()

        # Session for connection pooling
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "AI-Hype-Detector/1.0 (https://aihype.com)"}
        )

        logger.info("Initialized %s data source", self.source_name)

    def _check_rate_limit(self):
        """Check and enforce rate limiting"""
        current_time = time.time()

        # Remove requests older than 1 hour
        one_hour_ago = current_time - 3600
        self._request_times = [t for t in self._request_times if t > one_hour_ago]

        # Check if we're at the rate limit
        if len(self._request_times) >= self.rate_limit:
            sleep_time = 3600 - (current_time - self._request_times[0]) + 1
            if sleep_time > 0:
                logger.warning(
                    "Rate limit reached for %s, sleeping %.1fs",
                    self.source_name,
                    sleep_time,
                )
                time.sleep(sleep_time)

        # Record this request
        self._request_times.append(current_time)

    def _make_request(
        self,
        url: str,
        method: str = "GET",
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        data: Optional[Dict] = None,
    ) -> requests.Response:
        """Make a rate-limited HTTP request with retry logic"""
        if not self.is_active:
            raise Exception(f"Data source {self.source_name} is disabled")

        # Check rate limit
        self._check_rate_limit()

        # Default headers
        if headers is None:
            headers = {}
        headers.update(self.session.headers)

        # Retry logic
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(
                    "Making %s request to %s (attempt %s)",
                    method,
                    url,
                    attempt + 1,
                )

                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    headers=headers,
                    data=data,
                    timeout=self.timeout,
                )

                response.raise_for_status()
                logger.debug("Request successful: %s", response.status_code)
                return response

            except requests.exceptions.RequestException as exc:
                if attempt < self.max_retries:
                    logger.warning(
                        "Request failed (attempt %s): %s, retrying in %ss",
                        attempt + 1,
                        exc,
                        self.retry_delay,
                    )
                    time.sleep(self.retry_delay)
                else:
                    logger.error(
                        "Request failed after %s attempts: %s",
                        self.max_retries + 1,
                        exc,
                    )
                    raise

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, "r", encoding="utf-8") as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            logger.warning("Config file not found: %s", config_path)
            return {}
        except yaml.YAMLError as exc:
            logger.error("Error loading config: %s", exc)
            return {}

    def validate_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Validate and clean data"""
        if data is None or data.empty:
            logger.warning("No data to validate for %s", self.source_name)
            return data

        required_columns = self.get_required_columns()
        missing_columns = set(required_columns) - set(data.columns)

        if missing_columns:
            logger.warning("Missing required columns: %s", missing_columns)
            for col in missing_columns:
                data[col] = None

        # Data type validation
        data_types = self.get_data_types()
        for col, expected_type in data_types.items():
            if col not in data.columns:
                continue
            try:
                if expected_type == "datetime":
                    data[col] = pd.to_datetime(data[col], errors="coerce")
                elif expected_type == "numeric":
                    data[col] = pd.to_numeric(data[col], errors="coerce")
                elif expected_type == "string":
                    data[col] = data[col].astype(str, errors="ignore")
            except Exception as exc:  # pylint: disable=broad-except
                logger.warning(
                    "Error converting %s to %s: %s", col, expected_type, exc
                )

        initial_count = len(data)
        data = data.drop_duplicates()
        if len(data) < initial_count:
            logger.info("Removed %s duplicate records", initial_count - len(data))

        return data

    @abstractmethod
    def extract(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        **kwargs,
    ) -> pd.DataFrame:
        """Extract data from the source"""

    def transform(self, data: pd.DataFrame) -> pd.DataFrame:
        """Transform extracted data to standard format"""
        if data is None or data.empty:
            return data

        data = data.copy()
        data["source_name"] = self.source_name
        data["source_type"] = self.source_type
        data["extracted_at"] = datetime.now()

        column_mapping = self.get_column_mapping()
        data = data.rename(columns=column_mapping)

        data["data_quality_score"] = 1.0

        return data

    def load(self, data: pd.DataFrame) -> int:
        """Load data to the database (placeholder - implemented by subclass)"""
        if data is None:
            return 0
        return len(data)

    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get the current status of the data pipeline"""
        return {
            "source_name": self.source_name,
            "is_active": self.is_active,
            "last_extraction": getattr(self, "_last_extraction", None),
            "records_extracted": getattr(self, "_records_extracted", 0),
            "success_rate": getattr(self, "_success_rate", 100.0),
            "error_count": getattr(self, "_error_count", 0),
        }

    def health_check(self) -> Dict[str, Any]:
        """Perform a health check on the data source"""
        try:
            response = self._make_request(self.api_endpoint)
            status = "healthy" if response.status_code < 400 else "degraded"
            return {
                "status": status,
                "response_time_ms": response.elapsed.total_seconds() * 1000,
                "last_check": datetime.now().isoformat(),
                "error": None,
            }
        except Exception as exc:  # pylint: disable=broad-except
            return {
                "status": "unhealthy",
                "response_time_ms": None,
                "last_check": datetime.now().isoformat(),
                "error": str(exc),
            }

    @abstractmethod
    def get_required_columns(self) -> List[str]:
        """Return list of required columns for this data source"""

    @abstractmethod
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping for columns"""

    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping for standard format"""
        return {}

    def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, "session"):
            self.session.close()
        logger.info("Cleaned up %s data source", self.source_name)

    def __enter__(self):
        """Context manager entry"""
        return self

    @staticmethod
    def _is_na_value(value: Any) -> bool:
        try:
            return pd.isna(value)
        except Exception:  # pylint: disable=broad-except
            return False

    def _clean_utf8_string(self, value: Any) -> Any:
        """Ensure values are safe UTF-8 strings with multiple fallback strategies."""
        if value is None or self._is_na_value(value):
            return None

        # Handle bytes/bytearray
        if isinstance(value, (bytes, bytearray, memoryview)):
            try:
                return value.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    return value.decode('latin-1')
                except UnicodeDecodeError:
                    return value.decode('utf-8', errors='replace')

        # Handle strings
        if isinstance(value, str):
            try:
                return value.encode('utf-8').decode('utf-8')
            except UnicodeError:
                return value.encode('utf-8', errors='replace').decode('utf-8')

        # Handle other types (numbers, bools, etc)
        return str(value)

    def _save_raw_to_datalake(
        self, raw_df: pd.DataFrame, table_name: str, if_exists: str = "append"
    ) -> int:
        """Save raw DataFrame snapshot to the Postgres data lake."""
        try:
            if raw_df is None or raw_df.empty:
                logger.warning("No data to save for table %s", table_name)
                return 0

            df_to_save = raw_df.copy()

            for col in df_to_save.columns:
                original_series = df_to_save[col]
                dtype_str = str(original_series.dtype).lower()

                needs_cleaning = (
                    is_object_dtype(original_series)
                    or is_string_dtype(original_series)
                    or isinstance(original_series.dtype, pd.CategoricalDtype)
                    or dtype_str.startswith("|s")
                    or "byte" in dtype_str
                )

                if not needs_cleaning:
                    continue

                # Convert to string first if needed
                if isinstance(original_series.dtype, pd.CategoricalDtype):
                    series = original_series.astype("object")
                elif needs_cleaning and not is_object_dtype(original_series):
                    series = original_series.astype("object")
                else:
                    series = original_series

                # Apply cleaning with error handling
                cleaned_series = series.apply(
                    lambda x: self._clean_utf8_string(x) if pd.notna(x) else x
                )
                df_to_save[col] = cleaned_series

            db_name = os.getenv("PG_DB_RAW", "db_raw")
            return self._raw_loader.save_to_db(
                df_to_save,
                table_name=table_name,
                db_name=db_name,
                if_exists=if_exists,
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning(
                "Failed to save raw data for %s (%s): %s",
                self.source_name,
                table_name,
                exc,
                exc_info=True
            )
            return 0

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()


class DataSourceError(Exception):
    """Custom exception for data source errors"""


class RateLimitError(DataSourceError):
    """Exception for rate limit violations"""


class ConfigurationError(DataSourceError):
    """Exception for configuration issues"""
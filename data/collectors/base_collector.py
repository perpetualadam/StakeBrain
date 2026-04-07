"""
Base class for all GitHub data source collectors.
Provides common functionality for data collection, validation, and database integration.
"""

import logging
import time
import requests
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
import hashlib
import json

try:
    from .config import CollectorConfig, RepositoryConfig
    from ..database import StakeBrainDB
except ImportError:
    from data.collectors.config import CollectorConfig, RepositoryConfig
    from data.database import StakeBrainDB


class DataCollectionError(Exception):
    """Custom exception for data collection errors."""
    pass


class BaseDataCollector(ABC):
    """
    Abstract base class for all data collectors.
    
    Provides common functionality for:
    - HTTP requests with rate limiting
    - Data validation and quality checks
    - Database integration with duplicate detection
    - Error handling and logging
    - Attribution and license compliance
    """
    
    def __init__(self, repository_name: str, db_path: str = None):
        """
        Initialize the data collector.
        
        Args:
            repository_name: Name of the repository configuration to use
            db_path: Optional path to database file (defaults to production DB)
        """
        self.repo_config = CollectorConfig.get_repository(repository_name)
        if not self.repo_config:
            raise ValueError(f"Unknown repository: {repository_name}")
        
        if not self.repo_config.enabled:
            raise ValueError(f"Repository {repository_name} is disabled")
        
        self.db_path = db_path or "data/stakebrain_production.db"
        self.db = None
        
        # Set up logging
        self._setup_logging()
        
        # Track collection statistics
        self.stats = {
            'requests_made': 0,
            'records_processed': 0,
            'records_inserted': 0,
            'records_updated': 0,
            'errors_encountered': 0,
            'start_time': None,
            'end_time': None
        }
        
        self.logger.info(f"Initialized {self.__class__.__name__} for {self.repo_config.name}")
        self.logger.info(f"License: {self.repo_config.license}")
        self.logger.info(f"Attribution: {self.repo_config.attribution}")
    
    def _setup_logging(self):
        """Set up logging for the collector."""
        self.logger = logging.getLogger(f"collector.{self.__class__.__name__}")
        self.logger.setLevel(getattr(logging, CollectorConfig.LOG_LEVEL))
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler (if log file specified)
        if CollectorConfig.LOG_FILE:
            try:
                file_handler = logging.FileHandler(CollectorConfig.LOG_FILE)
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)
            except Exception as e:
                self.logger.warning(f"Could not set up file logging: {e}")
    
    def _make_request(self, url: str, **kwargs) -> requests.Response:
        """
        Make HTTP request with rate limiting and error handling.
        
        Args:
            url: URL to request
            **kwargs: Additional arguments for requests.get()
            
        Returns:
            Response object
            
        Raises:
            DataCollectionError: If request fails after retries
        """
        self.stats['requests_made'] += 1
        
        for attempt in range(CollectorConfig.MAX_RETRIES):
            try:
                # Rate limiting
                if self.stats['requests_made'] > 1:
                    time.sleep(self.repo_config.rate_limit_delay)
                
                response = requests.get(
                    url, 
                    timeout=CollectorConfig.TIMEOUT_SECONDS,
                    **kwargs
                )
                response.raise_for_status()
                
                self.logger.debug(f"Successfully fetched: {url}")
                return response
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request attempt {attempt + 1} failed for {url}: {e}")
                if attempt == CollectorConfig.MAX_RETRIES - 1:
                    self.stats['errors_encountered'] += 1
                    raise DataCollectionError(f"Failed to fetch {url} after {CollectorConfig.MAX_RETRIES} attempts: {e}")
                
                # Exponential backoff
                time.sleep(2 ** attempt)
    
    def _get_database(self) -> StakeBrainDB:
        """Get database connection, creating if needed."""
        if self.db is None:
            self.db = StakeBrainDB(self.db_path)
        return self.db
    
    def _validate_data(self, data: Any, schema: Dict[str, type]) -> bool:
        """
        Validate data against expected schema.
        
        Args:
            data: Data to validate (dict or DataFrame row)
            schema: Expected schema {field_name: expected_type}
            
        Returns:
            True if valid, False otherwise
        """
        if not CollectorConfig.DATA_VALIDATION_ENABLED:
            return True
        
        try:
            for field, expected_type in schema.items():
                if field not in data:
                    self.logger.warning(f"Missing required field: {field}")
                    return False
                
                value = data[field]
                if value is not None and not isinstance(value, expected_type):
                    # Try type conversion for common cases
                    if expected_type == str:
                        data[field] = str(value)
                    elif expected_type == int:
                        data[field] = int(float(value))
                    elif expected_type == float:
                        data[field] = float(value)
                    else:
                        self.logger.warning(f"Field {field} has wrong type: {type(value)} (expected {expected_type})")
                        return False
            
            return True
            
        except (ValueError, TypeError) as e:
            self.logger.warning(f"Data validation error: {e}")
            return False
    
    def _generate_record_hash(self, record: Dict[str, Any], key_fields: List[str]) -> str:
        """
        Generate hash for duplicate detection.
        
        Args:
            record: Data record
            key_fields: Fields to use for hash generation
            
        Returns:
            SHA256 hash string
        """
        key_data = {field: record.get(field) for field in key_fields}
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.sha256(key_string.encode()).hexdigest()
    
    def _check_duplicate(self, table_name: str, record_hash: str) -> bool:
        """
        Check if record already exists in database.
        
        Args:
            table_name: Database table name
            record_hash: Hash of the record
            
        Returns:
            True if duplicate exists, False otherwise
        """
        if not CollectorConfig.DUPLICATE_CHECK_ENABLED:
            return False
        
        try:
            db = self._get_database()
            cursor = db.connection.cursor()
            
            # Check if we have a hash column in the table
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'data_hash' not in columns:
                # Add hash column if it doesn't exist
                cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN data_hash TEXT")
                db.connection.commit()
                return False
            
            # Check for existing hash
            cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE data_hash = ?", (record_hash,))
            count = cursor.fetchone()[0]
            
            return count > 0
            
        except Exception as e:
            self.logger.warning(f"Duplicate check failed: {e}")
            return False
    
    def start_collection(self):
        """Start data collection process."""
        self.stats['start_time'] = datetime.now(timezone.utc)
        self.logger.info(f"Starting data collection from {self.repo_config.name}")
    
    def end_collection(self):
        """End data collection process and log statistics."""
        self.stats['end_time'] = datetime.now(timezone.utc)
        duration = self.stats['end_time'] - self.stats['start_time']
        
        self.logger.info(f"Data collection completed in {duration}")
        self.logger.info(f"Statistics: {self.stats}")
        
        if self.db:
            self.db.close()
    
    @abstractmethod
    def collect_data(self) -> Dict[str, Any]:
        """
        Abstract method to implement data collection logic.
        
        Returns:
            Dictionary with collection results and statistics
        """
        pass
    
    @abstractmethod
    def get_data_schema(self) -> Dict[str, Dict[str, type]]:
        """
        Abstract method to define expected data schemas.
        
        Returns:
            Dictionary mapping table names to their schemas
        """
        pass

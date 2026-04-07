"""
Logging configuration for StakeBrain.
Provides structured logging with different levels and outputs.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import json
from datetime import datetime


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'sport'):
            log_entry['sport'] = record.sport
        if hasattr(record, 'bet_id'):
            log_entry['bet_id'] = record.bet_id
        if hasattr(record, 'edge'):
            log_entry['edge'] = record.edge
        if hasattr(record, 'stake'):
            log_entry['stake'] = record.stake
        
        return json.dumps(log_entry)


class BettingFilter(logging.Filter):
    """Filter for betting-related logs."""
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Filter betting logs."""
        return hasattr(record, 'bet_id') or 'bet' in record.getMessage().lower()


class PerformanceFilter(logging.Filter):
    """Filter for performance-related logs."""
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Filter performance logs."""
        performance_keywords = ['roi', 'yield', 'profit', 'loss', 'drawdown']
        message = record.getMessage().lower()
        return any(keyword in message for keyword in performance_keywords)


def setup_logging(config: Dict[str, Any]) -> None:
    """
    Setup comprehensive logging system.
    
    Args:
        config: Configuration dictionary
    """
    log_config = config.get('logging', {})
    log_level = log_config.get('level', 'INFO')
    log_file = log_config.get('file', 'logs/stakebrain.log')
    max_size = log_config.get('max_size', '10MB')
    backup_count = log_config.get('backup_count', 5)
    
    # Create logs directory
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert max_size to bytes
    size_multipliers = {'KB': 1024, 'MB': 1024**2, 'GB': 1024**3}
    if isinstance(max_size, str):
        for suffix, multiplier in size_multipliers.items():
            if max_size.upper().endswith(suffix):
                max_bytes = int(max_size[:-2]) * multiplier
                break
        else:
            max_bytes = 10 * 1024 * 1024  # Default 10MB
    else:
        max_bytes = max_size
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler with colored output
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)-20s - %(levelname)-8s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    root_logger.addHandler(console_handler)
    
    # Main log file handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(getattr(logging, log_level.upper()))
    file_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(file_format)
    root_logger.addHandler(file_handler)
    
    # Betting-specific log file
    betting_handler = logging.handlers.RotatingFileHandler(
        'logs/betting.log',
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    betting_handler.setLevel(logging.INFO)
    betting_handler.addFilter(BettingFilter())
    betting_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(betting_handler)
    
    # Performance log file
    performance_handler = logging.handlers.RotatingFileHandler(
        'logs/performance.log',
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    performance_handler.setLevel(logging.INFO)
    performance_handler.addFilter(PerformanceFilter())
    performance_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(performance_handler)
    
    # Error log file
    error_handler = logging.handlers.RotatingFileHandler(
        'logs/errors.log',
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(error_handler)
    
    # Debug log file (if debug enabled)
    if log_level.upper() == 'DEBUG':
        debug_handler = logging.handlers.RotatingFileHandler(
            'logs/debug.log',
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        debug_handler.setLevel(logging.DEBUG)
        debug_handler.setFormatter(file_format)
        root_logger.addHandler(debug_handler)
    
    # Configure specific loggers
    configure_specific_loggers()
    
    logging.info("Logging system initialized")


def configure_specific_loggers() -> None:
    """Configure specific loggers for different components."""
    
    # Reduce noise from external libraries
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('tweepy').setLevel(logging.WARNING)
    
    # Set appropriate levels for our modules
    logging.getLogger('stakebrain.engine').setLevel(logging.INFO)
    logging.getLogger('stakebrain.models').setLevel(logging.INFO)
    logging.getLogger('stakebrain.scrapers').setLevel(logging.WARNING)
    logging.getLogger('stakebrain.social').setLevel(logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the specified name.
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(f"stakebrain.{name}")


def log_bet(logger: logging.Logger, bet_data: Dict[str, Any]) -> None:
    """
    Log betting information with structured data.
    
    Args:
        logger: Logger instance
        bet_data: Betting data dictionary
    """
    logger.info(
        f"Bet placed: {bet_data.get('market', 'Unknown')}",
        extra={
            'bet_id': bet_data.get('id'),
            'sport': bet_data.get('sport'),
            'edge': bet_data.get('edge'),
            'stake': bet_data.get('stake'),
            'odds': bet_data.get('odds')
        }
    )


def log_performance(logger: logging.Logger, performance_data: Dict[str, Any]) -> None:
    """
    Log performance metrics with structured data.
    
    Args:
        logger: Logger instance
        performance_data: Performance data dictionary
    """
    logger.info(
        f"Performance update: ROI {performance_data.get('roi', 0):.2%}",
        extra=performance_data
    )


def log_error_with_context(logger: logging.Logger, error: Exception, 
                          context: Optional[Dict[str, Any]] = None) -> None:
    """
    Log error with additional context.
    
    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Additional context information
    """
    extra_data = context or {}
    logger.error(
        f"Error occurred: {str(error)}",
        exc_info=True,
        extra=extra_data
    )

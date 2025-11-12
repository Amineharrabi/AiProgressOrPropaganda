"""
Logging configuration for AI Hype Detection System
"""

import logging
from logging.handlers import RotatingFileHandler
import os


def configure_logging():
    """Configure application-wide logging"""
    log_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
    os.makedirs(log_dir, exist_ok=True)
    
    # Main application log
    main_log = os.path.join(log_dir, "app.log")
    
    # Standard format
    fmt = '%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s'
    datefmt = '%Y-%m-%d %H:%M:%S'
    
    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        datefmt=datefmt,
        handlers=[
            RotatingFileHandler(main_log, maxBytes=10*1024*1024, backupCount=5),
            logging.StreamHandler()
        ]
    )
    
    # Special configuration for data sources
    ds_logger = logging.getLogger('src.data_sources')
    ds_logger.setLevel(logging.DEBUG)
    
    # Error log
    error_log = os.path.join(log_dir, "errors.log")
    error_handler = RotatingFileHandler(
        error_log, maxBytes=5*1024*1024, backupCount=3
    )
    error_handler.setLevel(logging.WARNING)
    error_handler.setFormatter(logging.Formatter(fmt, datefmt))
    logging.getLogger().addHandler(error_handler)
import logging
import sys
from pathlib import Path
from datetime import datetime

# Configure logging
def setup_logger(name: str = "fengshui_ai", log_file: str = None, level: str = "INFO"):
    """
    Set up logger for the Feng Shui AI system.

    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    # Remove existing handlers
    logger.handlers = []

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (if specified)
    if log_file:
        # Create logs directory if needed
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # Add timestamp to log file name
        timestamp = datetime.now().strftime("%Y%m%d")
        log_file_with_time = str(log_path).replace('.log', f'_{timestamp}.log')

        file_handler = logging.FileHandler(log_file_with_time, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger

# Create default logger
logger = setup_logger()
"""Main entry point for Doomsday Tracker API with background scheduler"""
import logging
import signal
import sys
from app import app
from scheduler import start_scheduler, stop_scheduler
import config

logging.basicConfig(level=config.LOG_LEVEL, format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)


def signal_handler(sig, frame):
    """Handle graceful shutdown"""
    logger.info("Shutting down gracefully...")
    stop_scheduler()
    sys.exit(0)


if __name__ == '__main__':
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    logger.info("Starting Doomsday Tracker API...")

    # Start background scheduler
    start_scheduler()
    logger.info("Background data collection started")

    # Start Flask API
    logger.info(f"Starting API server on http://0.0.0.0:5000")
    logger.info(f"API documentation available at http://localhost:5000{config.API_PREFIX}")

    try:
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    except Exception as e:
        logger.error(f"Server error: {e}")
    finally:
        stop_scheduler()

"""Configuration settings for Doomsday API"""
import os

# Database
DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'doomsday.db')

# API Settings
API_VERSION = 'v1'
API_PREFIX = f'/api/{API_VERSION}'
CACHE_TTL = 300  # 5 minutes default cache

# Scraper Settings
REQUEST_TIMEOUT = 30
RETRY_ATTEMPTS = 3
RETRY_DELAY = 5  # seconds
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# Logging
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

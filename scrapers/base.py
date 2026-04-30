"""Base scraper classes with error handling and retry logic"""
import logging
import time
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import requests
from bs4 import BeautifulSoup
import config
from database import db


logging.basicConfig(level=config.LOG_LEVEL, format=config.LOG_FORMAT)


class BaseScraper(ABC):
    """Base class for all scrapers"""

    def __init__(self, name: str, url: str, category: str, metric_name: str,
                 source_type: str = 'scraper', reliability_score: int = 3):
        self.name = name
        self.url = url
        self.category = category
        self.metric_name = metric_name
        self.source_type = source_type
        self.reliability_score = reliability_score
        self.logger = logging.getLogger(self.name)

    @abstractmethod
    def parse(self, content: Any) -> Dict[str, Any]:
        """Parse content and return data dictionary
        Returns: {'value': numeric_value, 'value_text': str, 'unit': str, 'metadata': dict}
        """
        pass

    def fetch_with_retry(self) -> Optional[str]:
        """Fetch content with retry logic"""
        for attempt in range(config.RETRY_ATTEMPTS):
            try:
                headers = {'User-Agent': config.USER_AGENT}
                response = requests.get(
                    self.url,
                    headers=headers,
                    timeout=config.REQUEST_TIMEOUT,
                    verify=True
                )
                response.raise_for_status()
                return response.text
            except requests.exceptions.SSLError:
                # Retry with verify=False for SSL issues
                self.logger.warning(f"SSL error on {self.url}, retrying without verification")
                try:
                    response = requests.get(
                        self.url,
                        headers=headers,
                        timeout=config.REQUEST_TIMEOUT,
                        verify=False
                    )
                    response.raise_for_status()
                    return response.text
                except Exception as e:
                    self.logger.error(f"SSL retry failed: {e}")
            except Exception as e:
                self.logger.error(f"Attempt {attempt + 1} failed: {e}")
                if attempt < config.RETRY_ATTEMPTS - 1:
                    time.sleep(config.RETRY_DELAY)
                else:
                    db.record_source_failure(self.name, str(e))
        return None

    def run(self) -> bool:
        """Execute the scraper and save to database"""
        try:
            content = self.fetch_with_retry()
            if not content:
                return False

            data = self.parse(content)

            if data:
                db.save_metric(
                    category=self.category,
                    metric_name=self.metric_name,
                    value=data.get('value'),
                    value_text=data.get('value_text'),
                    unit=data.get('unit', ''),
                    source_url=self.url,
                    source_type=self.source_type,
                    reliability_score=self.reliability_score,
                    metadata=data.get('metadata')
                )
                db.record_source_success(self.name)
                self.logger.info(f"Successfully updated {self.category}/{self.metric_name}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {e}")
            db.record_source_failure(self.name, str(e))
            return False


class HTMLScraper(BaseScraper):
    """Scraper for HTML content using BeautifulSoup"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def fetch_with_retry(self) -> Optional[BeautifulSoup]:
        """Fetch and parse HTML"""
        html = super().fetch_with_retry()
        if html:
            return BeautifulSoup(html, 'html.parser')
        return None

    def run(self) -> bool:
        """Execute HTML scraper"""
        try:
            soup = self.fetch_with_retry()
            if not soup:
                return False

            data = self.parse(soup)

            if data:
                db.save_metric(
                    category=self.category,
                    metric_name=self.metric_name,
                    value=data.get('value'),
                    value_text=data.get('value_text'),
                    unit=data.get('unit', ''),
                    source_url=self.url,
                    source_type=self.source_type,
                    reliability_score=self.reliability_score,
                    metadata=data.get('metadata')
                )
                db.record_source_success(self.name)
                self.logger.info(f"Successfully updated {self.category}/{self.metric_name}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {e}")
            db.record_source_failure(self.name, str(e))
            return False


class JSONScraper(BaseScraper):
    """Scraper for JSON APIs"""

    def fetch_json(self) -> Optional[Dict]:
        """Fetch JSON content"""
        for attempt in range(config.RETRY_ATTEMPTS):
            try:
                headers = {'User-Agent': config.USER_AGENT}
                response = requests.get(
                    self.url,
                    headers=headers,
                    timeout=config.REQUEST_TIMEOUT
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                self.logger.error(f"Attempt {attempt + 1} failed: {e}")
                if attempt < config.RETRY_ATTEMPTS - 1:
                    time.sleep(config.RETRY_DELAY)
                else:
                    db.record_source_failure(self.name, str(e))
        return None

    def run(self) -> bool:
        """Execute JSON scraper"""
        try:
            json_data = self.fetch_json()
            if not json_data:
                return False

            data = self.parse(json_data)

            if data:
                db.save_metric(
                    category=self.category,
                    metric_name=self.metric_name,
                    value=data.get('value'),
                    value_text=data.get('value_text'),
                    unit=data.get('unit', ''),
                    source_url=self.url,
                    source_type=self.source_type,
                    reliability_score=self.reliability_score,
                    metadata=data.get('metadata')
                )
                db.record_source_success(self.name)
                self.logger.info(f"Successfully updated {self.category}/{self.metric_name}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {e}")
            db.record_source_failure(self.name, str(e))
            return False


class PlaywrightScraper(BaseScraper):
    """Scraper for JavaScript-heavy sites using Playwright"""

    async def fetch_with_playwright(self) -> Optional[str]:
        """Fetch content using Playwright"""
        from playwright.async_api import async_playwright

        for attempt in range(config.RETRY_ATTEMPTS):
            try:
                async with async_playwright() as p:
                    browser = await p.chromium.launch(headless=True)
                    page = await browser.new_page()
                    await page.goto(self.url, timeout=config.REQUEST_TIMEOUT * 1000)
                    await page.wait_for_load_state('networkidle')
                    content = await page.content()
                    await browser.close()
                    return content
            except Exception as e:
                self.logger.error(f"Playwright attempt {attempt + 1} failed: {e}")
                if attempt < config.RETRY_ATTEMPTS - 1:
                    time.sleep(config.RETRY_DELAY)
                else:
                    db.record_source_failure(self.name, str(e))
        return None

    def run(self) -> bool:
        """Execute Playwright scraper (synchronous wrapper)"""
        import asyncio

        try:
            # Run async function in sync context
            html = asyncio.run(self.fetch_with_playwright())
            if not html:
                return False

            soup = BeautifulSoup(html, 'html.parser')
            data = self.parse(soup)

            if data:
                db.save_metric(
                    category=self.category,
                    metric_name=self.metric_name,
                    value=data.get('value'),
                    value_text=data.get('value_text'),
                    unit=data.get('unit', ''),
                    source_url=self.url,
                    source_type=self.source_type,
                    reliability_score=self.reliability_score,
                    metadata=data.get('metadata')
                )
                db.record_source_success(self.name)
                self.logger.info(f"Successfully updated {self.category}/{self.metric_name}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {e}")
            db.record_source_failure(self.name, str(e))
            return False

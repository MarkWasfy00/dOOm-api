"""Resources category scrapers (using Playwright)"""
from scrapers.base import PlaywrightScraper


class DeforestationScraper(PlaywrightScraper):
    """Scrapes deforestation counter"""

    def __init__(self):
        super().__init__(
            name='deforestation',
            url='https://www.theworldcounts.com/embeds/counters/93',
            category='resources',
            metric_name='deforestation-hectares',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='counter')
            if element:
                value_text = element.get_text().strip()
                # Try to extract numeric value
                try:
                    value = float(value_text.replace(',', '').strip())
                    return {
                        'value': value,
                        'value_text': value_text,
                        'unit': 'hectares'
                    }
                except ValueError:
                    return {
                        'value': None,
                        'value_text': value_text,
                        'unit': 'hectares'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class YellowstoneAlertScraper(PlaywrightScraper):
    """Scrapes Yellowstone volcano alert level"""

    def __init__(self):
        super().__init__(
            name='yellowstone_volcano',
            url='https://www.usgs.gov/volcanoes/yellowstone',
            category='natural_disasters',
            metric_name='yellowstone-alert-level',
            reliability_score=4
        )

    def parse(self, soup):
        try:
            # Look for alert level text
            text = soup.get_text()
            alert_keywords = ['NORMAL', 'ADVISORY', 'WATCH', 'WARNING']

            for keyword in alert_keywords:
                if keyword in text.upper():
                    # Map to numeric level
                    level_map = {'NORMAL': 0, 'ADVISORY': 1, 'WATCH': 2, 'WARNING': 3}
                    return {
                        'value': level_map.get(keyword, 0),
                        'value_text': keyword,
                        'unit': 'alert level'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instances
deforestation_scraper = DeforestationScraper()
yellowstone_alert_scraper = YellowstoneAlertScraper()

ALL_RESOURCE_SCRAPERS = [
    deforestation_scraper
]

# Yellowstone is technically natural disasters, but groups with Playwright scrapers
ALL_PLAYWRIGHT_NDS = [
    yellowstone_alert_scraper
]

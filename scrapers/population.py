"""Population category scrapers (using Playwright)"""
from scrapers.base import PlaywrightScraper


class UrbanizedPopulationScraper(PlaywrightScraper):
    """Scrapes urbanized population percentage"""

    def __init__(self):
        super().__init__(
            name='urbanized_population',
            url='https://www.theworldcounts.com/embeds/counters/127',
            category='population',
            metric_name='urbanized-population-percentage',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='counter')
            if element:
                value_text = element.get_text().strip()
                # Try to extract numeric value
                try:
                    value = float(value_text.replace('%', '').replace(',', '').strip())
                    return {
                        'value': value,
                        'value_text': value_text,
                        'unit': 'percent'
                    }
                except ValueError:
                    return {
                        'value': None,
                        'value_text': value_text,
                        'unit': 'percent'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class InfertileMenScraper(PlaywrightScraper):
    """Scrapes infertile men percentage"""

    def __init__(self):
        super().__init__(
            name='infertile_men',
            url='https://www.theworldcounts.com/embeds/counters/76',
            category='population',
            metric_name='infertile-men-percentage',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='counter')
            if element:
                value_text = element.get_text().strip()
                try:
                    value = float(value_text.replace('%', '').replace(',', '').strip())
                    return {
                        'value': value,
                        'value_text': value_text,
                        'unit': 'percent'
                    }
                except ValueError:
                    return {
                        'value': None,
                        'value_text': value_text,
                        'unit': 'percent'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instances
urbanized_population_scraper = UrbanizedPopulationScraper()
infertile_men_scraper = InfertileMenScraper()

ALL_POPULATION_SCRAPERS = [
    urbanized_population_scraper,
    infertile_men_scraper
]

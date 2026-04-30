"""Disease category scrapers"""
from scrapers.base import HTMLScraper


class COVIDDeathsScraper(HTMLScraper):
    """Scrapes WHO COVID-19 deaths"""

    def __init__(self):
        super().__init__(
            name='covid_deaths',
            url='https://covid19.who.int/',
            category='disease',
            metric_name='covid-deaths-total',
            reliability_score=2
        )

    def parse(self, soup):
        try:
            # Try to find the deaths element (this is fragile)
            element = soup.find(class_='sc-AxjAm')
            if element:
                # Navigate through structure - this may need adjustment
                for _ in range(8):
                    element = element.find_next()
                    if element and 'death' in element.get_text().lower():
                        text = element.get_text().strip()
                        # Extract numeric value
                        deaths = text.replace(',', '').replace('deaths', '').strip()
                        try:
                            deaths_num = int(deaths)
                            return {
                                'value': deaths_num,
                                'value_text': f"{deaths_num:,}",
                                'unit': 'deaths'
                            }
                        except ValueError:
                            pass
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instance
covid_deaths_scraper = COVIDDeathsScraper()


class PesticideUsageScraper(HTMLScraper):
    """Scrapes The World Counts pesticide usage counter"""

    def __init__(self):
        super().__init__(
            name='pesticide_usage',
            url='https://www.theworldcounts.com/counters/use_of_chemicals_in_daily_life/effects_of_pesticides_on_humans',
            category='disease',
            metric_name='pesticides-used-ytd',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            # Look for the counter value on The World Counts page
            counter_elem = soup.find('div', class_='counter-value')
            if not counter_elem:
                # Try alternative selector
                counter_elem = soup.find(class_='value')

            if counter_elem:
                text = counter_elem.get_text().strip()
                # Remove commas and extract numeric value
                value_str = text.replace(',', '').replace('tonnes', '').strip()
                try:
                    value = float(value_str)
                    return {
                        'value': value,
                        'value_text': f"{value:,.0f}",
                        'unit': 'tonnes'
                    }
                except ValueError:
                    pass
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class GeneralDeathsScraper(HTMLScraper):
    """Scrapes The World Counts general deaths counter"""

    def __init__(self):
        super().__init__(
            name='general_deaths',
            url='https://www.theworldcounts.com/counters/world_population_counter/deaths',
            category='disease',
            metric_name='deaths-total-ytd',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            counter_elem = soup.find('div', class_='counter-value')
            if not counter_elem:
                counter_elem = soup.find(class_='value')

            if counter_elem:
                text = counter_elem.get_text().strip()
                value_str = text.replace(',', '').replace('deaths', '').strip()
                try:
                    value = float(value_str)
                    return {
                        'value': value,
                        'value_text': f"{value:,.0f}",
                        'unit': 'deaths'
                    }
                except ValueError:
                    pass
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


pesticide_scraper = PesticideUsageScraper()
general_deaths_scraper = GeneralDeathsScraper()

ALL_DISEASE_SCRAPERS = [
    covid_deaths_scraper,
    pesticide_scraper,
    general_deaths_scraper
]

"""Natural disasters category scrapers"""
from scrapers.base import HTMLScraper


class EarthquakeScraper(HTMLScraper):
    """Scrapes 24-hour earthquake count"""

    def __init__(self):
        super().__init__(
            name='earthquake_count',
            url='https://earthquaketrack.com/',
            category='natural_disasters',
            metric_name='earthquakes-24h',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            h4 = soup.find('h4')
            if h4:
                li = h4.find_next('li')
                if li:
                    text = li.get_text().strip()
                    # Extract number from text like "123 earthquakes in the past 24 hours"
                    count_str = text.replace('earthquakes in the past 24 hours', '').strip()
                    count = int(count_str)
                    return {
                        'value': count,
                        'value_text': str(count),
                        'unit': 'earthquakes'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class TsunamiAlertScraper(HTMLScraper):
    """Scrapes tsunami alert status"""

    def __init__(self):
        super().__init__(
            name='tsunami_alert',
            url='https://www.tsunami.gov/',
            category='natural_disasters',
            metric_name='tsunami-alert',
            reliability_score=5
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='content')
            if element:
                alert_text = element.get_text().strip()
                return {
                    'value': None,
                    'value_text': alert_text,
                    'unit': 'status'
                }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class CycloneNorthernScraper(HTMLScraper):
    """Scrapes northern hemisphere named storms"""

    def __init__(self):
        super().__init__(
            name='cyclone_northern',
            url='http://tropical.atmos.colostate.edu/Realtime/',
            category='natural_disasters',
            metric_name='cyclones-northern-hemisphere',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='hemisphere')
            if element:
                # Extract count from text
                text = element.get_text().strip()
                # Look for pattern like "Named Storms: 5"
                if 'Named Storms' in text:
                    parts = text.split(':')
                    if len(parts) > 1:
                        count = int(parts[1].strip())
                        return {
                            'value': count,
                            'value_text': str(count),
                            'unit': 'storms'
                        }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class CycloneSouthernScraper(HTMLScraper):
    """Scrapes southern hemisphere named storms"""

    def __init__(self):
        super().__init__(
            name='cyclone_southern',
            url='http://tropical.atmos.colostate.edu/Realtime/',
            category='natural_disasters',
            metric_name='cyclones-southern-hemisphere',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            # Find southern hemisphere section
            text = soup.get_text()
            if 'Southern Hemisphere' in text:
                lines = text.split('\n')
                for i, line in enumerate(lines):
                    if 'Southern Hemisphere' in line and i + 1 < len(lines):
                        next_line = lines[i + 1]
                        if 'Named Storms' in next_line:
                            parts = next_line.split(':')
                            if len(parts) > 1:
                                count = int(parts[1].strip())
                                return {
                                    'value': count,
                                    'value_text': str(count),
                                    'unit': 'storms'
                                }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class TaupoVolcanoScraper(HTMLScraper):
    """Scrapes Taupo volcano alert level"""

    def __init__(self):
        super().__init__(
            name='taupo_volcano',
            url='https://www.geonet.org.nz/volcano/taupo',
            category='natural_disasters',
            metric_name='taupo-alert-level',
            reliability_score=4
        )

    def parse(self, soup):
        try:
            # Search for alert level text
            text = soup.get_text()
            if 'Volcanic Alert Level' in text:
                lines = text.split('\n')
                for line in lines:
                    if 'Volcanic Alert Level' in line:
                        # Extract level number
                        parts = line.split(':')
                        if len(parts) > 1:
                            level_text = parts[1].strip()
                            return {
                                'value': None,
                                'value_text': level_text,
                                'unit': 'alert level'
                            }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class CampiFlegreiScraper(HTMLScraper):
    """Scrapes Campi Flegrei volcano alert level"""

    def __init__(self):
        super().__init__(
            name='campi_flegrei',
            url='https://www.ov.ingv.it/index.php/monitoraggio-sismico-e-vulcanico/campi-flegrei/campi-flegrei-attivita-recente',
            category='natural_disasters',
            metric_name='campi-flegrei-alert-level',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='ov-container-white')
            if element:
                text = element.get_text().strip()
                # Replace Italian terms
                text = text.replace('verde', '0').replace('giallo', '1').replace('arancione', '2').replace('rosso', '3')
                # Extract numeric alert level
                for char in text:
                    if char.isdigit() and char in '0123':
                        return {
                            'value': int(char),
                            'value_text': f"Level {char}",
                            'unit': 'alert level'
                        }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instances
earthquake_scraper = EarthquakeScraper()
tsunami_alert_scraper = TsunamiAlertScraper()
cyclone_northern_scraper = CycloneNorthernScraper()
cyclone_southern_scraper = CycloneSouthernScraper()
taupo_volcano_scraper = TaupoVolcanoScraper()
campi_flegrei_scraper = CampiFlegreiScraper()

ALL_NATURAL_DISASTER_SCRAPERS = [
    earthquake_scraper,
    tsunami_alert_scraper,
    cyclone_northern_scraper,
    cyclone_southern_scraper,
    taupo_volcano_scraper,
    campi_flegrei_scraper
]

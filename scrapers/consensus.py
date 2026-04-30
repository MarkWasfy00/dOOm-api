"""Consensus category scrapers"""
from scrapers.base import HTMLScraper


class DoomsdayClockScraper(HTMLScraper):
    """Scrapes the Bulletin of Atomic Scientists Doomsday Clock"""

    def __init__(self):
        super().__init__(
            name='doomsday_clock',
            url='https://thebulletin.org/doomsday-clock/',
            category='consensus',
            metric_name='doomsday-clock',
            reliability_score=4
        )

    def parse(self, soup):
        try:
            # Find h2 tag containing the clock time
            h2_tags = soup.find_all('h2')
            for h2 in h2_tags:
                text = h2.get_text().strip()
                if ':' in text and 'minute' in text.lower():
                    # Extract time (e.g., "90 SECONDS TO MIDNIGHT")
                    clock_time = text.strip()
                    return {
                        'value': None,
                        'value_text': clock_time,
                        'unit': 'time'
                    }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instance
doomsday_clock_scraper = DoomsdayClockScraper()

ALL_CONSENSUS_SCRAPERS = [
    doomsday_clock_scraper
]

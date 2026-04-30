"""Catastrophe category scrapers"""
from scrapers.base import HTMLScraper


class CyberThreatScraper(HTMLScraper):
    """Scrapes cybersecurity threat level"""

    def __init__(self):
        super().__init__(
            name='cyber_threat',
            url='https://www.cisecurity.org/cybersecurity-threats',
            category='catastrophe',
            metric_name='cyber-threat-level',
            reliability_score=3
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='c-alert__option')
            if element:
                threat_level = element.get_text().strip()
                return {
                    'value': None,
                    'value_text': threat_level,
                    'unit': 'level'
                }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class UFOSightingsScraper(HTMLScraper):
    """Scrapes current month UFO sightings"""

    def __init__(self):
        super().__init__(
            name='ufo_sightings',
            url='https://nuforc.org/ndx/?id=event',
            category='catastrophe',
            metric_name='ufo-sightings-current-month',
            reliability_score=2
        )

    def parse(self, soup):
        try:
            # Navigate through table structure
            table = soup.find('table')
            if table:
                row = table.find('tr')
                if row:
                    cells = row.find_all('td')
                    if len(cells) >= 2:
                        count_text = cells[1].get_text().strip()
                        count = int(count_text)
                        return {
                            'value': count,
                            'value_text': str(count),
                            'unit': 'sightings'
                        }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class UFOSightingsLastMonthScraper(HTMLScraper):
    """Scrapes last month UFO sightings"""

    def __init__(self):
        super().__init__(
            name='ufo_sightings_last_month',
            url='https://nuforc.org/ndx/?id=event',
            category='catastrophe',
            metric_name='ufo-sightings-last-month',
            reliability_score=2
        )

    def parse(self, soup):
        try:
            # Navigate to second row
            table = soup.find('table')
            if table:
                rows = table.find_all('tr')
                if len(rows) >= 2:
                    cells = rows[1].find_all('td')
                    if len(cells) >= 2:
                        count_text = cells[1].get_text().strip()
                        count = int(count_text)
                        return {
                            'value': count,
                            'value_text': str(count),
                            'unit': 'sightings'
                        }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class SolarFlaresScraper(HTMLScraper):
    """Scrapes NOAA solar flare forecast and parses probability levels"""

    def __init__(self):
        super().__init__(
            name='solar_flares',
            url='https://services.swpc.noaa.gov/text/3-day-forecast.txt',
            category='catastrophe',
            metric_name='solar-flare-forecast',
            reliability_score=5
        )

    def parse(self, soup):
        try:
            # Get plain text content
            text = soup.get_text()
            lines = text.split('\n')

            # Find the radio blackout probabilities section
            # Look for X-class, M-class, C-class flare probabilities
            x_class_prob = None
            m_class_prob = None
            c_class_prob = None
            alert_level = 'NORMAL'

            for i, line in enumerate(lines):
                # Look for probability lines (format: "X M C")
                if 'Radio Blackouts' in line or 'NOAA Scale' in line:
                    # Next few lines typically contain probabilities
                    for j in range(i, min(i+10, len(lines))):
                        parts = lines[j].strip().split()
                        # Try to find percentage values
                        if len(parts) >= 3:
                            try:
                                # Look for pattern like "01% 15% 40%"
                                if '%' in lines[j]:
                                    percentages = [p.replace('%', '') for p in parts if '%' in p]
                                    if len(percentages) >= 3:
                                        x_class_prob = int(percentages[0])
                                        m_class_prob = int(percentages[1])
                                        c_class_prob = int(percentages[2])
                                        break
                            except (ValueError, IndexError):
                                continue
                    break

            # Determine alert level based on X-class probability
            if x_class_prob is not None:
                if x_class_prob >= 20:
                    alert_level = 'CRITICAL'
                    level_value = 4
                elif x_class_prob >= 10:
                    alert_level = 'HIGH'
                    level_value = 3
                elif x_class_prob >= 5:
                    alert_level = 'ELEVATED'
                    level_value = 2
                elif m_class_prob >= 50:
                    alert_level = 'MODERATE'
                    level_value = 1
                else:
                    alert_level = 'NORMAL'
                    level_value = 0

                summary = f"{alert_level} - X:{x_class_prob}% M:{m_class_prob}% C:{c_class_prob}%"
            else:
                # Fallback: return first 15 lines as before
                forecast = '\n'.join(lines[:15]).strip()
                level_value = 0
                summary = forecast[:200] + '...' if len(forecast) > 200 else forecast

            return {
                'value': level_value,
                'value_text': summary,
                'unit': 'alert level',
                'metadata': {
                    'alert_level': alert_level,
                    'x_class_probability': x_class_prob,
                    'm_class_probability': m_class_prob,
                    'c_class_probability': c_class_prob
                }
            }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create scraper instances
cyber_threat_scraper = CyberThreatScraper()
ufo_sightings_scraper = UFOSightingsScraper()
ufo_sightings_last_month_scraper = UFOSightingsLastMonthScraper()
solar_flares_scraper = SolarFlaresScraper()


class ConflictDeathsMetric:
    """Static/semi-static metric for global conflict fatalities
    Data source: Vision of Humanity Global Peace Index
    Note: Updated annually or semi-annually based on GPI reports
    """

    def __init__(self):
        self.name = 'conflict_deaths'
        self.category = 'catastrophe'
        self.metric_name = 'conflict-deaths-annual'

    def run(self) -> bool:
        try:
            from database import db

            # Latest data from Global Peace Index 2025
            # 152,000 deaths in 2024 (59 active state-based conflicts)
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=152000,
                value_text="152,000",
                unit='deaths',
                source_url='https://www.visionofhumanity.org/maps/',
                source_type='manual',
                reliability_score=4,
                metadata={
                    'year': 2024,
                    'source': 'Global Peace Index 2025',
                    'note': 'Updated annually from GPI reports'
                }
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            from database import db
            db.record_source_failure(self.name, str(e))
            return False


class CountriesInConflictMetric:
    """Static/semi-static metric for countries in active conflict
    Data source: Vision of Humanity Global Peace Index
    """

    def __init__(self):
        self.name = 'countries_in_conflict'
        self.category = 'catastrophe'
        self.metric_name = 'countries-in-conflict'

    def run(self) -> bool:
        try:
            from database import db

            # Latest data from Global Peace Index 2025
            # 59 active state-based conflicts in 2025
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=59,
                value_text="59",
                unit='countries',
                source_url='https://www.visionofhumanity.org/maps/',
                source_type='manual',
                reliability_score=4,
                metadata={
                    'year': 2025,
                    'source': 'Global Peace Index 2025',
                    'note': 'Most since end of WWII',
                    'details': '17 countries with >1,000 deaths, 18 countries with >100 deaths'
                }
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            from database import db
            db.record_source_failure(self.name, str(e))
            return False


conflict_deaths_metric = ConflictDeathsMetric()
countries_in_conflict_metric = CountriesInConflictMetric()

ALL_CATASTROPHE_SCRAPERS = [
    cyber_threat_scraper,
    ufo_sightings_scraper,
    ufo_sightings_last_month_scraper,
    solar_flares_scraper,
    conflict_deaths_metric,
    countries_in_conflict_metric
]

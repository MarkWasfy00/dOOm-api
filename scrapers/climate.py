"""Climate category scrapers"""
from scrapers.base import HTMLScraper
import pandas as pd
import requests
import config


class NASATemperatureScraper(HTMLScraper):
    """Scrapes NASA global mean temperature"""

    def __init__(self):
        super().__init__(
            name='nasa_temperature',
            url='https://climate.nasa.gov/vital-signs/global-temperature/',
            category='climate',
            metric_name='global-temperature-anomaly',
            reliability_score=4
        )

    def parse(self, soup):
        try:
            element = soup.find(class_='value')
            if element:
                temp_text = element.get_text().strip()
                # Extract numeric value
                temp = float(temp_text.replace('°C', '').replace('+', '').strip())
                return {
                    'value': temp,
                    'value_text': f"{temp}°C",
                    'unit': '°C'
                }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


class SeaSurfaceTemperatureScraper:
    """Scrapes ECMWF sea surface temperature from CSV"""

    def __init__(self):
        self.name = 'sea_surface_temperature'
        self.url = 'https://sites.ecmwf.int/data/climatepulse/data/series/era5_daily_series_sst_60S-60N_ocean.csv'
        self.category = 'climate'
        self.metric_name = 'sea-surface-temperature'

    def run(self) -> bool:
        try:
            from database import db

            # Fetch CSV
            headers = {'User-Agent': config.USER_AGENT}
            response = requests.get(self.url, headers=headers, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()

            # Parse CSV with pandas
            from io import StringIO
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data, skiprows=30, delimiter=',', on_bad_lines='skip')

            # Get most recent temperature (column D = index 3)
            recent_temp = df.iloc[-1, 3]

            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=float(recent_temp),
                value_text=f"{recent_temp}°C",
                unit='°C',
                source_url=self.url,
                source_type='scraper',
                reliability_score=5
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            from database import db
            db.record_source_failure(self.name, str(e))
            return False


# Create scraper instances
nasa_temperature_scraper = NASATemperatureScraper()
sea_surface_temp_scraper = SeaSurfaceTemperatureScraper()


class WildfireDataScraper:
    """Scrapes Our World in Data wildfire CSV data"""

    def __init__(self):
        self.name = 'wildfire_data'
        self.url = 'https://raw.githubusercontent.com/owid/owid-datasets/master/datasets/Annual%20area%20burnt%20by%20wildfires%20-%20ourworldindata.org/Annual%20area%20burnt%20by%20wildfires%20-%20ourworldindata.org.csv'
        self.category = 'climate'
        self.metric_name = 'wildfire-area-burnt-annual'

    def run(self) -> bool:
        try:
            from database import db
            import requests

            # Fetch CSV
            headers = {'User-Agent': config.USER_AGENT}
            response = requests.get(self.url, headers=headers, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()

            # Parse CSV with pandas
            from io import StringIO
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data)

            # Get most recent year's data (world total)
            world_data = df[df['Entity'] == 'World'].sort_values('Year', ascending=False)

            if not world_data.empty:
                recent = world_data.iloc[0]
                area_burnt_ha = recent['Annual area burnt by wildfires']  # in hectares
                year = recent['Year']

                # Convert hectares to acres (1 hectare = 2.47105 acres)
                area_burnt_acres = area_burnt_ha * 2.47105

                db.save_metric(
                    category=self.category,
                    metric_name=self.metric_name,
                    value=area_burnt_ha,
                    value_text=f"{area_burnt_ha:,.0f} hectares ({area_burnt_acres:,.0f} acres)",
                    unit='hectares',
                    source_url=self.url,
                    source_type='scraper',
                    reliability_score=4,
                    metadata={'year': int(year), 'acres': area_burnt_acres}
                )
                db.record_source_success(self.name)
                return True
        except Exception as e:
            from database import db
            db.record_source_failure(self.name, str(e))
            return False


wildfire_scraper = WildfireDataScraper()

ALL_CLIMATE_SCRAPERS = [
    nasa_temperature_scraper,
    sea_surface_temp_scraper,
    wildfire_scraper
]

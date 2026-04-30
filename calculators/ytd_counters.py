"""Year-to-date counter calculators"""
from datetime import datetime
from database import db


class YTDCounter:
    """Base class for year-to-date counters"""

    def __init__(self, name: str, category: str, metric_name: str, annual_total: float,
                 unit: str, description: str = ''):
        self.name = name
        self.category = category
        self.metric_name = metric_name
        self.annual_total = annual_total
        self.unit = unit
        self.description = description

    def calculate(self) -> dict:
        """Calculate YTD value based on linear interpolation"""
        now = datetime.now()
        year_start = datetime(now.year, 1, 1)
        year_end = datetime(now.year + 1, 1, 1)

        total_minutes = (year_end - year_start).total_seconds() / 60
        elapsed_minutes = (now - year_start).total_seconds() / 60

        per_minute = self.annual_total / total_minutes
        ytd_value = per_minute * elapsed_minutes

        return {
            'value': ytd_value,
            'value_text': f"{ytd_value:,.0f}",
            'unit': self.unit,
            'metadata': {
                'annual_total': self.annual_total,
                'per_minute': per_minute,
                'description': self.description
            }
        }

    def run(self) -> bool:
        """Calculate and save to database"""
        try:
            data = self.calculate()
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=data['value'],
                value_text=data['value_text'],
                unit=data['unit'],
                source_type='calculation',
                reliability_score=4,  # Medium-high reliability
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


# Climate Counters
co2_emissions_counter = YTDCounter(
    name='co2_emissions',
    category='climate',
    metric_name='co2-emissions-ytd',
    annual_total=36_800_000_000,  # 36.8 billion tonnes/year
    unit='tonnes',
    description='CO2 emissions since January 1'
)

ice_melt_counter = YTDCounter(
    name='ice_melt',
    category='climate',
    metric_name='ice-melt-ytd',
    annual_total=550_000_000_000,  # 2.75 trillion tonnes / 5 years
    unit='tonnes',
    description='Ice melt since start of year'
)

# Disease Counters
cvd_counter = YTDCounter(
    name='cvd_developing',
    category='disease',
    metric_name='cardiovascular-developing-ytd',
    annual_total=67_000_000,  # 67 million/year
    unit='people',
    description='People developing cardiovascular disease YTD'
)

communicable_deaths_counter = YTDCounter(
    name='communicable_deaths',
    category='disease',
    metric_name='communicable-deaths-ytd',
    annual_total=7_300_000,  # 7.3 million/year
    unit='deaths',
    description='Communicable disease deaths YTD'
)

substance_deaths_counter = YTDCounter(
    name='substance_deaths',
    category='disease',
    metric_name='substance-deaths-ytd',
    annual_total=11_900_000,  # 11.9 million/year
    unit='deaths',
    description='Substance-related deaths YTD'
)

cancer_deaths_counter = YTDCounter(
    name='cancer_deaths',
    category='disease',
    metric_name='cancer-deaths-ytd',
    annual_total=10_000_000,  # 10 million/year (WHO 2025)
    unit='deaths',
    description='Cancer deaths YTD'
)

suicide_deaths_counter = YTDCounter(
    name='suicide_deaths',
    category='disease',
    metric_name='suicide-deaths-ytd',
    annual_total=727_000,  # 727,000/year (WHO 2021 data)
    unit='deaths',
    description='Suicide deaths YTD'
)

flu_deaths_counter = YTDCounter(
    name='flu_deaths',
    category='disease',
    metric_name='flu-deaths-ytd',
    annual_total=470_000,  # 470,000/year (WHO midpoint estimate)
    unit='deaths',
    description='Seasonal influenza deaths YTD'
)

amr_deaths_counter = YTDCounter(
    name='amr_deaths',
    category='disease',
    metric_name='amr-deaths-ytd',
    annual_total=1_270_000,  # 1.27 million/year (WHO 2019 estimate)
    unit='deaths',
    description='Antimicrobial resistance deaths YTD'
)

malaria_deaths_counter = YTDCounter(
    name='malaria_deaths',
    category='disease',
    metric_name='malaria-deaths-ytd',
    annual_total=610_000,  # 610,000/year (WHO 2024)
    unit='deaths',
    description='Malaria deaths YTD'
)

# AIDS deaths (uses minutes-based calculation with baseline)
class AIDSDeathCounter:
    """Special counter for AIDS deaths with baseline"""

    def __init__(self):
        self.name = 'aids_deaths'
        self.category = 'disease'
        self.metric_name = 'aids-deaths-total'
        self.baseline = 42_300_000  # As of Jan 1, 2024
        self.deaths_per_day = 1726

    def calculate(self) -> dict:
        """Calculate total AIDS deaths"""
        baseline_date = datetime(2024, 1, 1)
        now = datetime.now()

        elapsed_minutes = (now - baseline_date).total_seconds() / 60
        per_minute = self.deaths_per_day / (24 * 60)
        additional_deaths = per_minute * elapsed_minutes

        total = self.baseline + additional_deaths

        return {
            'value': total,
            'value_text': f"{total:,.0f}",
            'unit': 'deaths',
            'metadata': {
                'baseline': self.baseline,
                'deaths_per_day': self.deaths_per_day,
                'description': 'Total AIDS deaths since baseline (Jan 1, 2024)'
            }
        }

    def run(self) -> bool:
        try:
            data = self.calculate()
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=data['value'],
                value_text=data['value_text'],
                unit=data['unit'],
                source_type='calculation',
                reliability_score=4,
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


aids_counter = AIDSDeathCounter()

# Waste Counters
wastewater_counter = YTDCounter(
    name='wastewater_usage',
    category='waste',
    metric_name='wastewater-usage-ytd',
    annual_total=359_400_000_000,  # 359.4 billion
    unit='liters',
    description='Wastewater usage YTD'
)

plastic_counter = YTDCounter(
    name='plastic_produced',
    category='waste',
    metric_name='plastic-produced-ytd',
    annual_total=430_000_000,  # 430 million tonnes/year
    unit='tonnes',
    description='Plastic produced YTD'
)

municipal_waste_counter = YTDCounter(
    name='municipal_waste',
    category='waste',
    metric_name='municipal-waste-ytd',
    annual_total=2_120_000_000,  # 2.12 billion tonnes/year
    unit='tonnes',
    description='Municipal waste produced YTD'
)

# Population Counters (2025-2026 projections)
world_population_counter = YTDCounter(
    name='world_population',
    category='population',
    metric_name='world-population',
    annual_total=148_000_000,  # Growth from 8.192B to 8.340B
    unit='people',
    description='Current world population estimate'
)


class WorldPopulationCounter:
    """Special counter for world population with base + growth"""

    def __init__(self):
        self.name = 'world_population'
        self.category = 'population'
        self.metric_name = 'world-population'
        self.base_population = 8_192_000_000  # Jan 1, 2025
        self.target_population = 8_340_000_000  # Jan 1, 2026
        self.annual_growth = self.target_population - self.base_population

    def calculate(self) -> dict:
        """Calculate current world population"""
        now = datetime.now()
        year_start = datetime(2025, 1, 1)
        year_end = datetime(2026, 1, 1)

        total_minutes = (year_end - year_start).total_seconds() / 60
        elapsed_minutes = (now - year_start).total_seconds() / 60

        # Handle dates before 2025 or after 2026
        if now < year_start:
            current_pop = self.base_population
        elif now > year_end:
            current_pop = self.target_population
        else:
            per_minute = self.annual_growth / total_minutes
            current_pop = self.base_population + (per_minute * elapsed_minutes)

        return {
            'value': current_pop,
            'value_text': f"{current_pop:,.0f}",
            'unit': 'people',
            'metadata': {
                'base_population': self.base_population,
                'target_population': self.target_population,
                'description': 'Current world population estimate (2025-2026 projection)'
            }
        }

    def run(self) -> bool:
        try:
            data = self.calculate()
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=data['value'],
                value_text=data['value_text'],
                unit=data['unit'],
                source_type='calculation',
                reliability_score=4,
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


world_pop = WorldPopulationCounter()


# India + China population counter
class IndiaChinaPopulationCounter:
    """Counter for combined India + China population"""

    def __init__(self):
        self.name = 'india_china_population'
        self.category = 'population'
        self.metric_name = 'india-china-population'
        self.base_population = 2_879_000_000  # Jan 1, 2025
        self.target_population = 2_923_000_000  # Jan 1, 2026
        self.annual_growth = self.target_population - self.base_population

    def calculate(self) -> dict:
        now = datetime.now()
        year_start = datetime(2025, 1, 1)
        year_end = datetime(2026, 1, 1)

        total_minutes = (year_end - year_start).total_seconds() / 60
        elapsed_minutes = (now - year_start).total_seconds() / 60

        if now < year_start:
            current_pop = self.base_population
        elif now > year_end:
            current_pop = self.target_population
        else:
            per_minute = self.annual_growth / total_minutes
            current_pop = self.base_population + (per_minute * elapsed_minutes)

        return {
            'value': current_pop,
            'value_text': f"{current_pop:,.0f}",
            'unit': 'people',
            'metadata': {
                'description': 'Combined India + China population estimate'
            }
        }

    def run(self) -> bool:
        try:
            data = self.calculate()
            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=data['value'],
                value_text=data['value_text'],
                unit=data['unit'],
                source_type='calculation',
                reliability_score=4,
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


india_china_pop = IndiaChinaPopulationCounter()


# Landmass per person (derived from world population)
class LandmassPerPersonCounter:
    """Derived counter for landmass per person"""

    def __init__(self):
        self.name = 'landmass_per_person'
        self.category = 'population'
        self.metric_name = 'landmass-per-person'
        self.total_landmass_sqm = 148_326_000_000_000  # 148.326 trillion square meters

    def calculate(self) -> dict:
        # Get current world population from database
        metric = db.get_metric('population', 'world-population')

        if metric and metric.get('value'):
            world_pop = metric['value']
            sqm_per_person = self.total_landmass_sqm / world_pop

            return {
                'value': sqm_per_person,
                'value_text': f"{sqm_per_person:.2f}",
                'unit': 'square meters',
                'metadata': {
                    'total_landmass': self.total_landmass_sqm,
                    'world_population': world_pop,
                    'description': 'Square meters of landmass per person'
                }
            }
        return None

    def run(self) -> bool:
        try:
            data = self.calculate()
            if not data:
                return False

            db.save_metric(
                category=self.category,
                metric_name=self.metric_name,
                value=data['value'],
                value_text=data['value_text'],
                unit=data['unit'],
                source_type='calculation',
                reliability_score=5,
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


landmass_per_person = LandmassPerPersonCounter()


# List of all YTD counters
ALL_YTD_COUNTERS = [
    co2_emissions_counter,
    ice_melt_counter,
    cvd_counter,
    communicable_deaths_counter,
    substance_deaths_counter,
    cancer_deaths_counter,
    suicide_deaths_counter,
    flu_deaths_counter,
    amr_deaths_counter,
    malaria_deaths_counter,
    aids_counter,
    wastewater_counter,
    plastic_counter,
    municipal_waste_counter,
    world_pop,
    india_china_pop,
    landmass_per_person
]


def run_all_ytd_counters():
    """Execute all YTD calculations"""
    for counter in ALL_YTD_COUNTERS:
        counter.run()

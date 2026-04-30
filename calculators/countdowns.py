"""Countdown calculators for various future events"""
from datetime import datetime, timedelta
from database import db


class CountdownCalculator:
    """Base class for countdown calculators"""

    def __init__(self, name: str, category: str, metric_name: str, target_date: datetime, description: str = ''):
        self.name = name
        self.category = category
        self.metric_name = metric_name
        self.target_date = target_date
        self.description = description

    def calculate(self) -> dict:
        """Calculate days until target date"""
        now = datetime.now()
        delta = self.target_date - now
        days = delta.days

        return {
            'value': days,
            'value_text': f"{days} days",
            'unit': 'days',
            'metadata': {
                'target_date': self.target_date.isoformat(),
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
                reliability_score=5,  # High reliability
                metadata=data['metadata']
            )
            db.record_source_success(self.name)
            return True
        except Exception as e:
            db.record_source_failure(self.name, str(e))
            return False


# Catastrophe Countdowns
apophis_countdown = CountdownCalculator(
    name='apophis_countdown',
    category='catastrophe',
    metric_name='apophis-countdown',
    target_date=datetime(2029, 4, 13),
    description='Days until Apophis asteroid close approach'
)

climate_1_5_countdown = CountdownCalculator(
    name='climate_1.5_countdown',
    category='climate',
    metric_name='countdown-1.5c',
    target_date=datetime(2029, 7, 1),  # Example date - needs verification
    description='Days until 1.5°C warming threshold'
)

# Resource Countdowns (from Sept 20, 2023 baseline)
BASE_DATE = datetime(2023, 9, 20)

oil_countdown = CountdownCalculator(
    name='oil_countdown',
    category='resources',
    metric_name='oil-days-remaining',
    target_date=BASE_DATE + timedelta(days=(46 * 365 + 103)),
    description='Days until oil depletion at current consumption'
)

coal_countdown = CountdownCalculator(
    name='coal_countdown',
    category='resources',
    metric_name='coal-days-remaining',
    target_date=BASE_DATE + timedelta(days=(135 * 365 + 103)),
    description='Days until coal depletion at current consumption'
)

natgas_countdown = CountdownCalculator(
    name='natgas_countdown',
    category='resources',
    metric_name='natural-gas-days-remaining',
    target_date=BASE_DATE + timedelta(days=(45 * 365 + 103)),
    description='Days until natural gas depletion at current consumption'
)

fish_countdown = CountdownCalculator(
    name='fish_countdown',
    category='resources',
    metric_name='fish-days-remaining',
    target_date=BASE_DATE + timedelta(days=(24 * 365 + 103)),
    description='Days until fish stock depletion at current consumption'
)

water_countdown = CountdownCalculator(
    name='water_countdown',
    category='resources',
    metric_name='water-days-remaining',
    target_date=BASE_DATE + timedelta(days=(6 * 365 + 103)),
    description='Days until water demand exceeds supply'
)


# List of all countdown calculators
ALL_COUNTDOWNS = [
    apophis_countdown,
    climate_1_5_countdown,
    oil_countdown,
    coal_countdown,
    natgas_countdown,
    fish_countdown,
    water_countdown
]


def run_all_countdowns():
    """Execute all countdown calculations"""
    for countdown in ALL_COUNTDOWNS:
        countdown.run()

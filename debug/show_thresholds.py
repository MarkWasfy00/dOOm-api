"""Show all threshold definitions and current status"""
from app import app
from forecasting.threshold_calculator import METRIC_THRESHOLDS, ThresholdCalculator
from database import db
import json

print("=" * 80)
print("DOOMSDAY TRACKER - THRESHOLD DEFINITIONS")
print("=" * 80)
print("\nThresholds are critical values that indicate dangerous levels.")
print("The system calculates 'days to threshold' based on current trends.\n")

# Group by category
categories = {
    'CLIMATE': ['co2-emissions-ytd', 'countdown-1.5c', 'ice-melt-ytd', 'nasa-global-temp'],
    'POPULATION': ['world-population', 'landmass-per-person'],
    'RESOURCES': ['oil-days-remaining', 'natural-gas-days-remaining', 'water-days-remaining',
                  'fish-days-remaining', 'coal-days-remaining'],
    'DISEASE': ['aids-deaths-total', 'communicable-deaths-ytd'],
    'WASTE': ['plastic-produced-ytd', 'municipal-waste-ytd'],
    'NATURAL DISASTERS': ['earthquakes-24h'],
    'CATASTROPHE': ['apophis-countdown']
}

for category, metric_names in categories.items():
    print(f"\n{'='*80}")
    print(f"{category}")
    print(f"{'='*80}\n")

    for metric_name in metric_names:
        if metric_name in METRIC_THRESHOLDS:
            threshold = METRIC_THRESHOLDS[metric_name]
            direction = "↑ Dangerous if ABOVE" if threshold['direction'] == 'above' else "↓ Dangerous if BELOW"

            print(f"Metric: {metric_name}")
            print(f"  Threshold: {threshold['value']:,} {threshold['unit']}")
            print(f"  Label: {threshold['label']}")
            print(f"  Direction: {direction}")
            print()

print("\n" + "=" * 80)
print("CURRENT STATUS - CHECKING ACTIVE THRESHOLDS")
print("=" * 80 + "\n")

# Get predictions to calculate current thresholds
client = app.test_client()
response = client.get('/api/v1/predictions/summary?min_confidence=0')
data = response.get_json()

active_thresholds = []

for category, predictions in data.get('predictions_by_category', {}).items():
    for pred in predictions:
        if pred.get('threshold'):
            threshold = pred['threshold']
            active_thresholds.append({
                'category': category,
                'metric': pred['metric'],
                'current_value': pred['current']['value'],
                'threshold_value': threshold.get('threshold'),
                'days_left': threshold.get('days_left'),
                'years_left': threshold.get('years_left'),
                'label': threshold.get('label'),
                'status': threshold.get('status'),
                'exceeded': threshold.get('already_exceeded', False)
            })

# Sort by urgency (days left)
active_thresholds.sort(key=lambda x: x['days_left'] if x['days_left'] is not None else 999999)

if active_thresholds:
    print(f"Found {len(active_thresholds)} metrics with active threshold tracking:\n")

    for i, t in enumerate(active_thresholds, 1):
        status_emoji = {
            'CRITICAL': '🔴',
            'WARNING': '🟠',
            'CONCERN': '🟡',
            'MONITOR': '🔵',
            'SAFE': '🟢'
        }.get(t['status'], '⚪')

        print(f"{i}. {status_emoji} {t['metric'].upper()}")
        print(f"   Category: {t['category']}")
        print(f"   Current Value: {t['current_value']:,.0f}")
        print(f"   Threshold: {t['threshold_value']:,.0f} ({t['label']})")

        if t['exceeded']:
            print(f"   Status: ⚠️ THRESHOLD ALREADY EXCEEDED!")
        elif t['days_left'] is not None:
            if t['days_left'] < 365:
                print(f"   Days to Threshold: {t['days_left']} days")
            else:
                print(f"   Days to Threshold: {t['days_left']} days (~{t['years_left']} years)")
            print(f"   Status: {t['status']}")
        else:
            print(f"   Status: Trend not headed toward threshold (SAFE)")

        print()
else:
    print("No active threshold tracking found. Run prediction generation to calculate thresholds.")

print("\n" + "=" * 80)
print("THRESHOLD STATUS LEVELS")
print("=" * 80)
print("""
🔴 CRITICAL: Less than 1 year until threshold
🟠 WARNING:  1-2 years until threshold
🟡 CONCERN:  2-5 years until threshold
🔵 MONITOR:  More than 5 years until threshold
🟢 SAFE:     Trend moving away from threshold
""")

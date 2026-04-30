"""Test if new thresholds are showing on dashboard"""
from app import app
import json

client = app.test_client()

print("=" * 80)
print("TESTING NEW THRESHOLDS ON DASHBOARD")
print("=" * 80)

# Check predictions endpoint
response = client.get('/api/v1/predictions/summary?min_confidence=0')
data = response.get_json()

print(f"\nTotal predictions: {data.get('total_predictions')}")

# Check disease predictions
disease_preds = data.get('predictions_by_category', {}).get('disease', [])
print(f"\nDisease predictions: {len(disease_preds)}")

# Check for new metrics with thresholds
new_metrics = ['cancer-deaths-ytd', 'suicide-deaths-ytd', 'flu-deaths-ytd',
               'amr-deaths-ytd', 'malaria-deaths-ytd']

print("\n" + "=" * 80)
print("NEW METRICS WITH THRESHOLD WARNINGS:")
print("=" * 80 + "\n")

found_count = 0
for pred in disease_preds:
    metric_name = pred.get('metric')
    if metric_name in new_metrics:
        threshold = pred.get('threshold')

        print(f"Metric: {metric_name}")
        print(f"  Current Value: {pred.get('current', {}).get('value'):,.0f}")
        print(f"  Has Threshold: {threshold is not None}")

        if threshold:
            found_count += 1
            print(f"  Threshold Value: {threshold.get('threshold'):,.0f}")
            print(f"  Label: {threshold.get('label')}")
            print(f"  Days to Threshold: {threshold.get('days_left')}")
            print(f"  Status: {threshold.get('status')}")
            if threshold.get('already_exceeded'):
                print(f"  WARNING: THRESHOLD EXCEEDED!")
        else:
            print(f"  Threshold: Not calculated (needs more data points)")
        print()

print(f"\nSummary: {found_count}/{len(new_metrics)} new metrics have threshold warnings")

# Check what the dashboard will show
print("\n" + "=" * 80)
print("WHAT WILL APPEAR ON DASHBOARD:")
print("=" * 80 + "\n")

if found_count == 0:
    print("No threshold warnings yet because:")
    print("  1. Metrics are newly added (< 1 day old)")
    print("  2. Threshold calculator needs historical data to calculate trend")
    print("  3. Need at least 2-3 data points for trend analysis")
    print("\nThey will appear after:")
    print("  - Metrics run for 1-2 days to build history")
    print("  - Next daily prediction cycle (8 AM UTC)")
    print("  - Or restart app and wait ~1 hour for data collection")
else:
    print(f"{found_count} threshold warnings are now visible on dashboard!")
    print("\nTo see them:")
    print("  1. Start app: python main.py")
    print("  2. Open: http://localhost:5000/")
    print("  3. Look for colored badges at bottom of metric cards")
    print("  4. Filter by 'disease' category to see new metrics")

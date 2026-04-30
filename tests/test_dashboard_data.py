"""Test that dashboard will receive all new metrics"""
from app import app
import json

client = app.test_client()

# Test summary endpoint
print("=== TESTING /api/v1/summary ===\n")
response = client.get('/api/v1/summary')
data = response.get_json()

print(f"Total metrics: {data.get('total_metrics')}")
print(f"\nCategories returned: {list(data.get('categories', {}).keys())}")

# Check each category for new metrics
new_metrics_to_find = {
    'disease': ['cancer-deaths-ytd', 'suicide-deaths-ytd', 'flu-deaths-ytd', 'amr-deaths-ytd', 'malaria-deaths-ytd'],
    'climate': ['hottest-temperature-record'],
    'catastrophe': ['conflict-deaths-annual', 'countries-in-conflict']
}

print("\n=== CHECKING FOR NEW METRICS ===\n")
for category, expected_metrics in new_metrics_to_find.items():
    metrics_in_cat = data.get('categories', {}).get(category, [])
    metric_names = [m['metric'] for m in metrics_in_cat]

    print(f"{category.upper()}:")
    for expected in expected_metrics:
        found = expected in metric_names
        status = "[OK]" if found else "[MISSING]"
        print(f"  {status} {expected}")
        if found:
            metric_data = next(m for m in metrics_in_cat if m['metric'] == expected)
            print(f"       Value: {metric_data.get('value_text', 'N/A')}")
    print()

# Test predictions endpoint
print("=== TESTING /api/v1/predictions/summary ===\n")
response = client.get('/api/v1/predictions/summary?min_confidence=0')
data = response.get_json()

print(f"Total predictions: {data.get('total_predictions')}")
if data.get('predictions_by_category'):
    for category, preds in data.get('predictions_by_category', {}).items():
        print(f"  {category}: {len(preds)} predictions")

print("\n=== DASHBOARD DATA FORMAT CHECK ===")
summary_response = client.get('/api/v1/summary')
summary_data = summary_response.get_json()
print("Summary endpoint has 'categories' key:", 'categories' in summary_data)
print("Categories is a dict:", isinstance(summary_data.get('categories'), dict))
if summary_data.get('categories'):
    print("Sample category data type:", type(list(summary_data['categories'].values())[0]))

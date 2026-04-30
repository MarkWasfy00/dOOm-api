"""Test script for new metrics"""
from app import app
from database import db

# Test metrics in database
print("=== TESTING DATABASE ===\n")

# Disease metrics
metrics = [
    ('disease', 'cancer-deaths-ytd', 'Cancer Deaths YTD'),
    ('disease', 'suicide-deaths-ytd', 'Suicide Deaths YTD'),
    ('disease', 'flu-deaths-ytd', 'Flu Deaths YTD'),
    ('disease', 'amr-deaths-ytd', 'AMR Deaths YTD'),
    ('disease', 'malaria-deaths-ytd', 'Malaria Deaths YTD'),
]

# Climate metrics
metrics.extend([
    ('climate', 'hottest-temperature-record', 'Hottest Temperature Record'),
])

# Catastrophe metrics
metrics.extend([
    ('catastrophe', 'conflict-deaths-annual', 'Conflict Deaths'),
    ('catastrophe', 'countries-in-conflict', 'Countries in Conflict'),
])

print("Database Metrics:")
for category, metric_name, display_name in metrics:
    data = db.get_metric(category, metric_name)
    if data:
        print(f"[OK] {display_name}: {data.get('value_text', 'N/A')} {data.get('unit', '')}")
    else:
        print(f"[FAIL] {display_name}: NOT FOUND")

# Test API
print("\n=== TESTING API ===\n")

client = app.test_client()

# Test disease category
response = client.get('/api/v1/disease')
data = response.get_json()
disease_metrics = data.get('metrics', [])
print(f"Disease Category: {len(disease_metrics)} metrics")

cancer_found = any('cancer' in m.get('metric_name', '') for m in disease_metrics)
suicide_found = any('suicide' in m.get('metric_name', '') for m in disease_metrics)
print(f"  Cancer metric: {'[OK]' if cancer_found else '[FAIL]'}")
print(f"  Suicide metric: {'[OK]' if suicide_found else '[FAIL]'}")

# Test climate category
response = client.get('/api/v1/climate')
data = response.get_json()
climate_metrics = data.get('metrics', [])
print(f"\nClimate Category: {len(climate_metrics)} metrics")

hottest_found = any('hottest' in m.get('metric_name', '') for m in climate_metrics)
print(f"  Hottest temp: {'[OK]' if hottest_found else '[FAIL]'}")

# Test catastrophe category
response = client.get('/api/v1/catastrophe')
data = response.get_json()
catastrophe_metrics = data.get('metrics', [])
print(f"\nCatastrophe Category: {len(catastrophe_metrics)} metrics")

conflict_metrics = [m for m in catastrophe_metrics if 'conflict' in m.get('metric_name', '')]
print(f"  Conflict metrics: {len(conflict_metrics)} found")
for m in conflict_metrics:
    print(f"    - {m.get('metric_name')}: {m.get('value_text')}")

# Test summary endpoint
response = client.get('/api/v1/summary')
data = response.get_json()
print(f"\nSummary endpoint categories: {list(data.keys())}")

print("\n=== TEST COMPLETE ===")

"""Check API responses"""
from app import app

client = app.test_client()

# Test disease category
print("=== DISEASE CATEGORY ===")
response = client.get('/api/v1/disease')
data = response.get_json()

if data and 'metrics' in data:
    print(f"Total metrics: {len(data['metrics'])}\n")
    for metric in data['metrics']:
        print(f"  - {metric.get('metric')}: {metric.get('value_text')}")
else:
    print("No data returned")

# Test catastrophe category
print("\n=== CATASTROPHE CATEGORY ===")
response = client.get('/api/v1/catastrophe')
data = response.get_json()

if data and 'metrics' in data:
    print(f"Total metrics: {len(data['metrics'])}\n")
    for metric in data['metrics']:
        print(f"  - {metric.get('metric')}: {metric.get('value_text')}")
else:
    print("No data returned")

# Test climate category
print("\n=== CLIMATE CATEGORY ===")
response = client.get('/api/v1/climate')
data = response.get_json()

if data and 'metrics' in data:
    print(f"Total metrics: {len(data['metrics'])}\n")
    for metric in data['metrics']:
        print(f"  - {metric.get('metric')}: {metric.get('value_text')}")
else:
    print("No data returned")

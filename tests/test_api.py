"""Quick test script to verify the API is working"""
import sys
import os

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

print("Testing Doomsday Tracker API Components...")
print("=" * 60)

# Test 1: Database initialization
print("\n1. Testing database initialization...")
try:
    from database import db
    print("✓ Database module imported successfully")
    print(f"✓ Database path: {db.db_path}")
except Exception as e:
    print(f"✗ Database error: {e}")
    sys.exit(1)

# Test 2: Calculators
print("\n2. Testing calculators...")
try:
    from calculators.countdowns import run_all_countdowns
    from calculators.ytd_counters import run_all_ytd_counters

    run_all_countdowns()
    print("✓ Countdown calculators executed")

    run_all_ytd_counters()
    print("✓ YTD counters executed")

    # Check if data was saved
    metrics = db.get_all_metrics()
    print(f"✓ {len(metrics)} metrics stored in database")
except Exception as e:
    print(f"✗ Calculator error: {e}")
    import traceback
    traceback.print_exc()

# Test 3: Test a simple scraper (without actually fetching)
print("\n3. Testing scraper modules...")
try:
    from scrapers.catastrophe import cyber_threat_scraper
    from scrapers.climate import nasa_temperature_scraper
    print(f"✓ Cyber threat scraper loaded: {cyber_threat_scraper.name}")
    print(f"✓ NASA temperature scraper loaded: {nasa_temperature_scraper.name}")
except Exception as e:
    print(f"✗ Scraper import error: {e}")

# Test 4: Flask app
print("\n4. Testing Flask app...")
try:
    from app import app
    print("✓ Flask app imported successfully")

    with app.test_client() as client:
        # Test root endpoint
        response = client.get('/')
        print(f"✓ Root endpoint status: {response.status_code}")

        # Test summary endpoint
        response = client.get('/api/v1/summary')
        print(f"✓ Summary endpoint status: {response.status_code}")

        # Test climate category
        response = client.get('/api/v1/climate')
        if response.status_code == 200:
            data = response.get_json()
            print(f"✓ Climate category: {len(data.get('metrics', []))} metrics")
        else:
            print(f"  Climate category status: {response.status_code}")
except Exception as e:
    print(f"✗ Flask app error: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Scheduler
print("\n5. Testing scheduler...")
try:
    from scheduler import setup_scheduler
    print("✓ Scheduler module imported successfully")
except Exception as e:
    print(f"✗ Scheduler error: {e}")

print("\n" + "=" * 60)
print("✓ All component tests completed!")
print("\nSample Metrics in Database:")
print("-" * 60)

# Show some sample metrics
categories = {}
for metric in db.get_all_metrics()[:10]:
    cat = metric['category']
    if cat not in categories:
        categories[cat] = []
    categories[cat].append(metric['metric_name'])

for cat, metrics in categories.items():
    print(f"\n{cat.upper()}:")
    for m in metrics:
        print(f"  - {m}")

print("\n" + "=" * 60)
print("Ready to start! Run: python main.py")

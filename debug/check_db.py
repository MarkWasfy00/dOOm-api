"""Check database contents"""
import sqlite3

conn = sqlite3.connect('doomsday.db')
cursor = conn.cursor()

# Get all metrics in relevant categories
cursor.execute('''
    SELECT category, metric_name, value_text, unit
    FROM metrics
    WHERE category IN ('disease', 'catastrophe', 'climate')
    ORDER BY category, metric_name
''')

rows = cursor.fetchall()

print(f"\n{'Category':<15} {'Metric Name':<45} {'Value':<20} {'Unit':<10}")
print("=" * 95)

for row in rows:
    category, metric_name, value_text, unit = row
    print(f"{category:<15} {metric_name:<45} {value_text:<20} {unit:<10}")

conn.close()

print(f"\nTotal metrics: {len(rows)}")

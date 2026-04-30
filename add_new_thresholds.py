"""
Add thresholds for the 12 new metrics we just implemented.

Run this to see proposed thresholds, then I'll add them to the system.
"""

print("=" * 80)
print("PROPOSED THRESHOLDS FOR NEW METRICS")
print("=" * 80)
print()

proposed_thresholds = {
    # Disease metrics (YTD counters)
    'cancer-deaths-ytd': {
        'value': 12_000_000,  # 12 million/year (WHO projects 10M currently, 20M by 2030)
        'unit': 'deaths',
        'direction': 'above',
        'label': 'Critical Cancer Death Rate',
        'reasoning': 'WHO estimates 10M deaths/year currently. 12M would be 20% increase indicating crisis.'
    },

    'suicide-deaths-ytd': {
        'value': 1_000_000,  # 1 million/year
        'unit': 'deaths',
        'direction': 'above',
        'label': 'Mental Health Crisis',
        'reasoning': 'Currently ~727K/year. 1M would be 37% increase indicating global mental health catastrophe.'
    },

    'flu-deaths-ytd': {
        'value': 1_000_000,  # 1 million/year (pandemic levels)
        'unit': 'deaths',
        'direction': 'above',
        'label': 'Influenza Pandemic',
        'reasoning': 'Normal: 290-650K/year. 1M would indicate pandemic like 1918 Spanish flu.'
    },

    'amr-deaths-ytd': {
        'value': 2_000_000,  # 2 million/year
        'unit': 'deaths',
        'direction': 'above',
        'label': 'AMR Death Crisis',
        'reasoning': 'Currently 1.27M/year. Doubling would indicate antibiotics becoming ineffective.'
    },

    'malaria-deaths-ytd': {
        'value': 1_000_000,  # 1 million/year
        'unit': 'deaths',
        'direction': 'above',
        'label': 'Malaria Resurgence',
        'reasoning': 'Currently 610K/year. 1M would indicate major setback in malaria control.'
    },

    # Catastrophe metrics
    'conflict-deaths-annual': {
        'value': 500_000,  # 500K deaths/year (major war threshold)
        'unit': 'deaths',
        'direction': 'above',
        'label': 'Major Global Conflict',
        'reasoning': 'Currently 152K/year (2024). 500K would approach WWII casualty rates.'
    },

    'countries-in-conflict': {
        'value': 100,  # 100 countries
        'unit': 'countries',
        'direction': 'above',
        'label': 'Worldwide Conflict Escalation',
        'reasoning': 'Currently 59 countries (highest since WWII). 100 would be unprecedented.'
    },

    # Note: hottest-temperature-record is static, no threshold needed
}

print("\nDISEASE THRESHOLDS:")
print("-" * 80)
for metric in ['cancer-deaths-ytd', 'suicide-deaths-ytd', 'flu-deaths-ytd', 'amr-deaths-ytd', 'malaria-deaths-ytd']:
    t = proposed_thresholds[metric]
    print(f"\n{metric}")
    print(f"  Threshold: {t['value']:,} {t['unit']}")
    print(f"  Label: {t['label']}")
    print(f"  Reasoning: {t['reasoning']}")

print("\n\nCATASTROPHE THRESHOLDS:")
print("-" * 80)
for metric in ['conflict-deaths-annual', 'countries-in-conflict']:
    t = proposed_thresholds[metric]
    print(f"\n{metric}")
    print(f"  Threshold: {t['value']:,} {t['unit']}")
    print(f"  Label: {t['label']}")
    print(f"  Reasoning: {t['reasoning']}")

print("\n\n" + "=" * 80)
print("TO IMPLEMENT THESE THRESHOLDS:")
print("=" * 80)
print("""
1. I can add these to: forecasting/threshold_calculator.py
2. They'll appear automatically on the dashboard after next prediction run
3. The system will calculate "days to threshold" for each one
4. You'll see warnings like "94 days to threshold" when approaching these values

Would you like me to add these thresholds to the system? (yes/no)
""")

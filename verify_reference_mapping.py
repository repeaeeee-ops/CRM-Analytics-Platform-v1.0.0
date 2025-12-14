"""
Script to verify AmoCRM Dashboard data mapping against reference CSV
"""
import pandas as pd
import json
import sys
import os
from pathlib import Path

# Fix Windows console encoding issues
if sys.platform == 'win32':
    try:
        # Set console to UTF-8
        os.system('chcp 65001 >nul 2>&1')
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# Read the reference CSV
print("=" * 80)
print("READING REFERENCE CSV")
print("=" * 80)

csv_path = Path('data/amo_events_reference.csv')
if not csv_path.exists():
    print(f"❌ ERROR: CSV file not found at {csv_path.absolute()}")
    sys.exit(1)

# CSV structure:
# Row 1 (0-indexed): English column headers (event_id, lead_id, lead_name, etc.)
# Rows 2-9 (1-8 0-indexed): Metadata, descriptions, category labels, Russian headers
# Row 10 (9 0-indexed): Export date
# Row 11+ (10+ 0-indexed): Actual data

df = None
encodings = ['utf-8-sig', 'utf-8', 'cp1251', 'latin-1']

for encoding in encodings:
    try:
        print(f"Trying encoding: {encoding}...")
        # Read with header=0 (first row), skip metadata rows 2-10 (1-9 in 0-indexed)
        df = pd.read_csv(
            csv_path, 
            header=0,  # First row contains English column headers
            skiprows=range(1, 10),  # Skip rows 1-9 (metadata)
            low_memory=False, 
            encoding=encoding, 
            on_bad_lines='skip'
        )
        print(f"✅ Successfully read CSV with encoding: {encoding}")
        break
    except Exception as e:
        print(f"❌ Failed with {encoding}: {str(e)[:100]}")
        continue

if df is None:
    print("❌ ERROR: Could not read CSV with any encoding")
    sys.exit(1)

print(f"\nTotal rows: {len(df)}")
print(f"Total columns: {len(df.columns)}")
print("\nColumn names:")
for i, col in enumerate(df.columns, 1):
    print(f"{i:3d}. {col}")

# Key columns we're interested in
key_columns = [
    'lead_name',
    'lead_market_request', 
    'lead_property_type',
    'lead_source',
    'lead_responsible_user_group',
    'contacts_id',
    'contacts_phones'
]

print("\n" + "=" * 80)
print("KEY COLUMNS ANALYSIS")
print("=" * 80)

for col in key_columns:
    if col in df.columns:
        non_null = df[col].notna().sum()
        unique_vals = df[col].nunique()
        sample_values = df[col].dropna().unique()[:5]
        
        print(f"\n{col}:")
        print(f"  Non-null values: {non_null}/{len(df)} ({non_null/len(df)*100:.1f}%)")
        print(f"  Unique values: {unique_vals}")
        try:
            print(f"  Sample values: {sample_values.tolist()}")
        except:
            print(f"  Sample values: [encoding error - values present but cannot display]")
    else:
        print(f"\n{col}: NOT FOUND IN CSV")

# Analyze specific fields
print("\n" + "=" * 80)
print("LEAD_MARKET_REQUEST VALUES")
print("=" * 80)
if 'lead_market_request' in df.columns:
    market_values = df['lead_market_request'].value_counts()
    print(market_values)

print("\n" + "=" * 80)
print("LEAD_PROPERTY_TYPE VALUES")
print("=" * 80)
if 'lead_property_type' in df.columns:
    property_values = df['lead_property_type'].value_counts()
    print(property_values)

# Sample data for verification
print("\n" + "=" * 80)
print("SAMPLE DATA (First 3 rows)")
print("=" * 80)
sample_cols = ['lead_id', 'lead_name', 'lead_market_request', 'lead_property_type', 'lead_source']
available_cols = [col for col in sample_cols if col in df.columns]
print(df[available_cols].head(3).to_string())

# Build comprehensive mapping comparison table
print("\n" + "=" * 80)
print("COMPREHENSIVE MAPPING COMPARISON TABLE")
print("=" * 80)

# Define expected mappings with validation
mapping_comparison = [
    {
        'ui_column': 'Lead Name',
        'backend_field': 'lead_name',
        'csv_column': 'lead_name',
        'frontend_accessor': 'e.lead_name',
        'backend_mapping': 'get_custom_field_value(lead, "name") or lead.get("name")',
        'expected_values': None,  # Any string
    },
    {
        'ui_column': 'Lead Market Request',
        'backend_field': 'lead_market_request',
        'csv_column': 'lead_market_request',
        'frontend_accessor': 'e.lead_market_request',
        'backend_mapping': 'get_custom_field_value(lead, "market")',
        'expected_values': ['Primary', 'Secondary', 'Both'],  # Should be market types, not deal names
    },
    {
        'ui_column': 'Lead Property Type',
        'backend_field': 'lead_property_type',
        'csv_column': 'lead_property_type',
        'frontend_accessor': 'e.lead_property_type',
        'backend_mapping': 'get_custom_field_value(lead, "property_type")',
        'expected_values': ['Condominium', 'Villa', 'All', 'Land', 'Townhouse'],
    },
    {
        'ui_column': 'Lead Source',
        'backend_field': 'lead_source',
        'csv_column': 'lead_source',
        'frontend_accessor': 'e.lead_source',
        'backend_mapping': 'get_custom_field_value(lead, "lead_source")',
        'expected_values': None,  # Various sources
    },
    {
        'ui_column': 'AMO Group',
        'backend_field': 'lead_responsible_user_group',
        'csv_column': 'lead_responsible_user_group',
        'frontend_accessor': 'e.lead_responsible_user_group',
        'backend_mapping': 'Extracted from responsible user group',
        'expected_values': ['Bali', 'Phuket-Ru', 'Phuket-En', 'Admins', 'Call-center'],
    },
]

print("\n| UI Column | Backend Field | CSV Column | Frontend Accessor | Status | Comment |")
print("|-----------|---------------|------------|-------------------|--------|---------|")

issues_found = []
for mapping in mapping_comparison:
    csv_exists = mapping['csv_column'] in df.columns
    status = "✅" if csv_exists else "❌"
    comment = ""
    
    if csv_exists:
        # Validate values
        unique_vals = df[mapping['csv_column']].dropna().unique()
        sample = df[mapping['csv_column']].dropna().head(3).tolist()
        
        # Check if values match expected
        if mapping['expected_values']:
            unexpected = [v for v in unique_vals[:10] if v not in mapping['expected_values'] and str(v) not in ['', 'nan', 'None']]
            if unexpected:
                comment = f"⚠️ Unexpected values: {unexpected[:3]}"
                issues_found.append({
                    'field': mapping['csv_column'],
                    'issue': f"Unexpected values found: {unexpected[:3]}",
                    'expected': mapping['expected_values']
                })
            else:
                comment = "✅ Values match expected types"
        else:
            comment = f"✅ {len(unique_vals)} unique values"
    else:
        comment = "❌ Column not found in CSV"
        issues_found.append({
            'field': mapping['csv_column'],
            'issue': "Column not found in CSV"
        })
    
    print(f"| {mapping['ui_column']} | {mapping['backend_field']} | {mapping['csv_column']} | {mapping['frontend_accessor']} | {status} | {comment} |")

# Summary of issues
if issues_found:
    print("\n" + "=" * 80)
    print("ISSUES FOUND")
    print("=" * 80)
    for issue in issues_found:
        print(f"⚠️ {issue['field']}: {issue['issue']}")
        if 'expected' in issue:
            print(f"   Expected: {issue['expected']}")
else:
    print("\n" + "=" * 80)
    print("✅ NO ISSUES FOUND - All mappings are correct!")
    print("=" * 80)

print("\n" + "=" * 80)
print("VERIFICATION COMPLETE")
print("=" * 80)

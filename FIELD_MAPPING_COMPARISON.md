# Field Mapping Comparison Table

## Current Backend → Frontend Mappings

| UI Column (Frontend) | Backend Field | AmoCRM Source | Custom Field ID | Expected Data Type | Notes |
|---------------------|---------------|---------------|-----------------|-------------------|-------|
| **Lead Name** | `lead_name` | `lead.name` | N/A (direct field) | String | Deal/Lead title from AmoCRM |
| **Lead Market Request** | `lead_market_request` | Custom field `market` | 722819 | String | Market type (Primary/Secondary/Rent) |
| **Lead Property Type** | `lead_property_type` | Custom field `property_type` | 726475 | String | Property type (Apartment/Villa/Condo) |
| Источник из статистики | `lead_source` | Custom field `lead_source` | 722813 | String | Lead source (Meta Ads/Google/etc) |
| AMO Group | `lead_responsible_user_group` | AmoCRM API `/users/{id}` | N/A (from user object) | String | User's group name |
| Контакты ID | `contacts_id` | `contact.id` | N/A (from contact object) | Integer | Contact ID (numeric) |
| Телефоны | `contacts_phones` | `contact.custom_fields.PHONE` | N/A (standard field) | String | Phone numbers (comma-separated) |

## Verification Checklist

### For `lead_name`
- [ ] Check if Google Sheets "Lead Name" column contains deal titles
- [ ] Verify dashboard shows deal titles in "Lead Name" column
- [ ] Confirm these match AmoCRM deal names

### For `lead_market_request`
- [ ] Check if Google Sheets "Lead Market Request" column contains market types
- [ ] Verify dashboard shows market types (not deal names!)
- [ ] Confirm custom field ID 722819 is correct for "Market" field

### For `lead_property_type`
- [ ] Check if Google Sheets "Lead Property Type" column contains property types
- [ ] Verify dashboard shows property types
- [ ] Confirm custom field ID 726475 is correct for "Property Type" field

## Potential Issues

### Issue 1: Custom Field IDs Incorrect
**Symptom**: Dashboard shows wrong data in columns
**Cause**: Custom field IDs 722819 or 726475 point to different fields
**Solution**: Update `custom_field_mapping` in `amo_events_service.py`

### Issue 2: Fields Swapped
**Symptom**: Deal names appear in "Market Request" column
**Cause**: Field mappings are reversed
**Solution**: Swap the field assignments in backend

### Issue 3: Data Quality
**Symptom**: Some rows have correct data, others don't
**Cause**: Inconsistent data entry in AmoCRM
**Solution**: Data cleanup in AmoCRM (not a code issue)

## How to Verify

### Step 1: Run Diagnostic Script
```bash
cd c:\Users\Desctop\Desktop\crm-analytics-platform
python check_field_mappings.py
```

This will show actual values from AmoCRM API for the last 5 leads.

### Step 2: Compare with Dashboard
1. Open http://localhost:3000/all-data
2. Find the same lead IDs from diagnostic output
3. Compare values in columns

### Step 3: Compare with Google Sheets
1. Open Google Sheets reference table
2. Find the same lead IDs
3. Compare values in columns

### Step 4: Compare with AmoCRM
1. Open AmoCRM web interface
2. Open one of the leads
3. Check:
   - Deal name (top of page)
   - Custom field "Market"
   - Custom field "Property Type"

## Expected Results

If mappings are **CORRECT**, you should see:
- ✅ Dashboard "Lead Name" = Google Sheets "Lead Name" = AmoCRM deal name
- ✅ Dashboard "Lead Market Request" = Google Sheets "Lead Market Request" = AmoCRM "Market" field
- ✅ Dashboard "Lead Property Type" = Google Sheets "Lead Property Type" = AmoCRM "Property Type" field

If mappings are **INCORRECT**, you might see:
- ❌ Dashboard "Lead Market Request" shows deal names instead of market types
- ❌ Dashboard "Lead Name" shows market types instead of deal names
- ❌ Values don't match between dashboard and Google Sheets

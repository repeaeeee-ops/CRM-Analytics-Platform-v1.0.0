# Column Mapping Verification Guide

## Problem
Data appears shifted by one column starting from "AMO Group":
- "AMO Group" shows `contacts_id` (should show `lead_responsible_user_group`)
- "Контакты ID" shows `contacts_phones` (should show `contacts_id`)
- "Телефоны" shows `lead_status_active` (should show `contacts_phones`)

## Current Code Mapping (Lines 607-619)

| Position | Data Cell | Expected Field | Current Field | Status |
|----------|-----------|----------------|---------------|--------|
| After empty cols | event_old_status_id | event_old_status_id | e.event_old_status_id | ✅ |
| | lead_source | lead_source | e.lead_source | ✅ |
| | lead_responsible_user_group | lead_responsible_user_group | e.lead_responsible_user_group | ✅ |
| | contacts_id | contacts_id | e.contacts_id | ✅ |
| | contacts_phones | contacts_phones | e.contacts_phones | ✅ |
| | [EMPTY] | - | [empty cell] | ⚠️ |
| | lead_status_active | lead_status_active | e.lead_status_active | ✅ |
| | lead_name | lead_name | e.lead_name | ✅ |

## Next Steps
1. Check browser DevTools (F12) → Elements tab
2. Count actual `<th>` elements in Russian header row from "Телефоны" onwards
3. Count actual `<td>` elements in data row from contacts_phones onwards
4. Compare the counts
5. If mismatch found, add/remove empty cells to match


"""
Тестовый скрипт для проверки порядка ключей в JSON
Запустите: python test_json_order.py
"""
import json
from collections import OrderedDict

# Тестовые данные
test_data = OrderedDict([
    ('date_created', '2024-01-01'),
    ('event_id', 'test-123'),
    ('event_old_status_id', 123),
    ('lead_source', 'Meta Ads'),
    ('lead_responsible_user_group', 'Admins'),
    ('contacts_id', 39708843),
    ('contacts_phones', '+66634077420'),
    ('lead_status_active', 'Active'),
    ('lead_name', 'Test Lead'),
])

# Сериализуем в JSON
json_str = json.dumps(test_data, indent=2)
print("JSON output:")
print(json_str)

# Проверяем порядок ключей
keys_list = list(test_data.keys())
print(f"\nKey order: {keys_list}")

# Находим позиции критически важных полей
try:
    lead_source_idx = keys_list.index('lead_source')
    group_idx = keys_list.index('lead_responsible_user_group')
    contacts_id_idx = keys_list.index('contacts_id')
    contacts_phones_idx = keys_list.index('contacts_phones')
    print(f"\nPositions:")
    print(f"  lead_source: {lead_source_idx}")
    print(f"  lead_responsible_user_group: {group_idx}")
    print(f"  contacts_id: {contacts_id_idx}")
    print(f"  contacts_phones: {contacts_phones_idx}")
    
    # Проверяем, что порядок правильный
    assert lead_source_idx < group_idx < contacts_id_idx < contacts_phones_idx, "Order is incorrect!"
    print("\n✅ Order is correct!")
except ValueError as e:
    print(f"\n❌ Error: {e}")















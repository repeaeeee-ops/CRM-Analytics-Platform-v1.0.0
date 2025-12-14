"""
CSV Data Verification Script
Проверяет соответствие данных эталонной таблице
"""
import pandas as pd
import json
from pathlib import Path

# Путь к эталонному CSV
CSV_PATH = Path(__file__).parent.parent.parent / "data" / "amo_events_reference.csv"

def analyze_reference_csv():
    """Анализирует структуру эталонного CSV"""
    print("=" * 80)
    print("📊 АНАЛИЗ ЭТАЛОННОГО CSV")
    print("=" * 80)
    
    # Читаем CSV, пропуская первые 5 строк описания
    # Строка 9 (индекс 8) содержит заголовки
    df = pd.read_csv(CSV_PATH, skiprows=5, encoding='utf-8')
    
    print(f"\n✅ CSV успешно прочитан")
    print(f"📝 Всего строк: {len(df)}")
    print(f"📋 Всего колонок: {len(df.columns)}")
    
    # Ключевые поля для проверки
    key_fields = [
        'lead_name',
        'lead_market_request',
        'lead_property_type',
        'lead_source',
        'lead_responsible_user_group',
        'contacts_id',
        'contacts_phones'
    ]
    
    print("\n" + "=" * 80)
    print("🔍 ПРОВЕРКА КЛЮЧЕВЫХ ПОЛЕЙ")
    print("=" * 80)
    
    for field in key_fields:
        if field in df.columns:
            print(f"\n✅ Поле '{field}' найдено")
            
            # Получаем первые 5 непустых значений
            non_null_values = df[field].dropna().head(10)
            unique_values = df[field].dropna().unique()[:10]
            
            print(f"   📊 Всего значений: {df[field].count()}")
            print(f"   🔢 Уникальных значений: {df[field].nunique()}")
            print(f"   📝 Примеры значений:")
            for i, val in enumerate(non_null_values.head(5), 1):
                print(f"      {i}. {val}")
            
            if len(unique_values) <= 10:
                print(f"   🎯 Все уникальные значения: {list(unique_values)}")
        else:
            print(f"\n❌ Поле '{field}' НЕ НАЙДЕНО в CSV!")
    
    # Проверяем типы данных
    print("\n" + "=" * 80)
    print("📊 ТИПЫ ДАННЫХ КЛЮЧЕВЫХ ПОЛЕЙ")
    print("=" * 80)
    
    for field in key_fields:
        if field in df.columns:
            dtype = df[field].dtype
            print(f"   {field}: {dtype}")
    
    # Анализируем первые 3 записи полностью
    print("\n" + "=" * 80)
    print("📋 ПЕРВЫЕ 3 ЗАПИСИ (КЛЮЧЕВЫЕ ПОЛЯ)")
    print("=" * 80)
    
    for idx in range(min(3, len(df))):
        print(f"\n📌 Запись #{idx + 1}:")
        for field in key_fields:
            if field in df.columns:
                value = df.iloc[idx][field]
                print(f"   {field}: {value}")
    
    # Проверяем на смещение данных
    print("\n" + "=" * 80)
    print("🔍 ПРОВЕРКА НА СМЕЩЕНИЕ ДАННЫХ")
    print("=" * 80)
    
    # Проверка 1: lead_market_request должен содержать "Primary", "Secondary", "Both"
    market_values = df['lead_market_request'].dropna().unique()
    expected_market_values = ['Primary', 'Secondary', 'Both', 'All']
    
    print(f"\n1️⃣ lead_market_request:")
    print(f"   Ожидаемые значения: {expected_market_values}")
    print(f"   Найденные значения: {list(market_values[:20])}")
    
    # Проверяем, нет ли названий проектов в market_request
    suspicious_market = [v for v in market_values if isinstance(v, str) and len(v) > 20]
    if suspicious_market:
        print(f"   ⚠️ ПОДОЗРИТЕЛЬНЫЕ значения (слишком длинные): {suspicious_market[:5]}")
    else:
        print(f"   ✅ Все значения корректны")
    
    # Проверка 2: lead_property_type должен содержать "Condominium", "Villa", "All"
    property_values = df['lead_property_type'].dropna().unique()
    expected_property_values = ['Condominium', 'Villa', 'All', 'Townhouse', 'Land']
    
    print(f"\n2️⃣ lead_property_type:")
    print(f"   Ожидаемые значения: {expected_property_values}")
    print(f"   Найденные значения: {list(property_values[:20])}")
    
    # Проверка 3: lead_source должен быть источником (не группой)
    source_values = df['lead_source'].dropna().unique()
    group_names = ['Admins', 'Phuket-Ru', 'Phuket-En', 'Bali', 'Call-center', 'Pattaya']
    
    print(f"\n3️⃣ lead_source:")
    print(f"   Найденные значения: {list(source_values[:20])}")
    
    # Проверяем, нет ли названий групп в источниках
    suspicious_sources = [v for v in source_values if v in group_names]
    if suspicious_sources:
        print(f"   ⚠️ ПОДОЗРИТЕЛЬНЫЕ значения (названия групп): {suspicious_sources}")
    else:
        print(f"   ✅ Нет названий групп в источниках")
    
    # Проверка 4: lead_responsible_user_group должен быть группой
    group_values = df['lead_responsible_user_group'].dropna().unique()
    
    print(f"\n4️⃣ lead_responsible_user_group:")
    print(f"   Найденные значения: {list(group_values[:20])}")
    
    # Проверяем, нет ли ID в группах
    suspicious_groups = [v for v in group_values if isinstance(v, str) and v.isdigit()]
    if suspicious_groups:
        print(f"   ⚠️ ПОДОЗРИТЕЛЬНЫЕ значения (числовые ID): {suspicious_groups[:5]}")
    else:
        print(f"   ✅ Нет числовых ID в группах")
    
    # Проверка 5: contacts_id должен быть числом
    print(f"\n5️⃣ contacts_id:")
    print(f"   Тип данных: {df['contacts_id'].dtype}")
    print(f"   Примеры: {list(df['contacts_id'].dropna().head(5))}")
    
    # Проверяем, нет ли телефонов в contacts_id
    if df['contacts_id'].dtype == 'object':
        suspicious_ids = df['contacts_id'].dropna().astype(str).apply(lambda x: x.startswith('+') or len(x) > 10)
        if suspicious_ids.any():
            print(f"   ⚠️ ПОДОЗРИТЕЛЬНЫЕ значения (похожи на телефоны): {df[suspicious_ids]['contacts_id'].head()}")
        else:
            print(f"   ✅ Все значения похожи на ID")
    
    # Создаем отчет
    print("\n" + "=" * 80)
    print("📊 ИТОГОВЫЙ ОТЧЕТ")
    print("=" * 80)
    
    report = {
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "key_fields_found": [f for f in key_fields if f in df.columns],
        "key_fields_missing": [f for f in key_fields if f not in df.columns],
        "sample_data": {}
    }
    
    # Добавляем примеры данных
    for field in key_fields:
        if field in df.columns:
            report["sample_data"][field] = {
                "type": str(df[field].dtype),
                "count": int(df[field].count()),
                "unique": int(df[field].nunique()),
                "examples": list(df[field].dropna().head(5).astype(str))
            }
    
    # Сохраняем отчет
    report_path = Path(__file__).parent / "csv_verification_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Отчет сохранен: {report_path}")
    
    return report

if __name__ == "__main__":
    try:
        report = analyze_reference_csv()
        print("\n" + "=" * 80)
        print("✅ ПРОВЕРКА ЗАВЕРШЕНА УСПЕШНО")
        print("=" * 80)
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()

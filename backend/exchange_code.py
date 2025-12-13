"""
Скрипт для обмена authorization code на access и refresh токены
"""
import httpx
import json
import os
from datetime import datetime, timedelta

# Credentials из интеграции
CLIENT_ID = "081eafcf-d64d-4a4c-b709-ab726e4fc1a7"
CLIENT_SECRET = None  # Будет загружен из .env если есть
REDIRECT_URI = "https://webhook.site/abd69d73-dc4b-4120-969e-5436b5f5401e"
BASE_URL = "https://ibgpropertyhkt.amocrm.ru"

# Authorization code от пользователя
AUTH_CODE = "def50200db9e09d13b4bc694e0cadecc6027869fc91c8797b049ea24096f791590e1a46d6890a5263038c87e8995cd708e4c9c8287485fb66873b549f388546872fb65bc6ff34af3702ca60986abab72f683eb04b2466afe3d8d72c042e272a9f566e15a4d5505de96cd544f2f4574bf5401a5a4aba52d987e6e146b8c55f08e6ad02cb71b72930e57a18f4f0db998a73c5de9fb8581c00f28b4610638ba0b4be64159d5b873d611fb9aa7abef1c349ac60288ee630d7a82e86e5024cb27edd09e1040db5c774ddea1f1d17a8978c43da201a4e54f6a792df7e30f11bec334d3f8bd99b60d95da082c6a3ef703caf402bee5ccc242c2f4be2f9d759da4d38ccc8aa1859f5d60604be560e362c3d0c97576bb0a414472c4ce19036982e76610a0d0eef5ec08a5fa53eae09fcf242cbbb60d6957856c7c00a63eb9094ee85198672e6dc773899064bf3ddb337847733e9a3b4e86d94aaeae440b050f61517e6c5b577a99621d920f6339e39a6d582d5d1d5b64ebee2ac103e54faceec3f3d14c1dc3c58a8d0de97a8df0355de5474144d7098393ea3cdd9f82fb1471bc525bef9dfedd1e17b269272a3cc8f5d98fa605b0dd6143aa8dcfc232438582e8ea2dae332fef1fb79f705d74c67d786e10d67384b5b03e973db96b2216dd50379dc2cd45baaacf94f3ba04dc9471e6fa5a134ee71a3e40ed7a078a0ad1e26d69211ff48b7e28b355e89513719d9eb0"

async def exchange_code_for_tokens():
    """Обмен authorization code на access и refresh токены"""
    
    # Попробуем загрузить CLIENT_SECRET из .env
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('AMOCRM_CLIENT_SECRET='):
                    global CLIENT_SECRET
                    CLIENT_SECRET = line.split('=', 1)[1].strip().strip('"').strip("'")
                    break
    
    print("=" * 60)
    print("ОБМЕН AUTHORIZATION CODE НА ТОКЕНЫ")
    print("=" * 60)
    print(f"\n📋 Параметры:")
    print(f"   Base URL: {BASE_URL}")
    print(f"   Client ID: {CLIENT_ID}")
    print(f"   Client Secret: {'✅ Загружен' if CLIENT_SECRET else '❌ Не найден'}")
    print(f"   Redirect URI: {REDIRECT_URI}")
    print(f"   Auth Code: {AUTH_CODE[:50]}...{AUTH_CODE[-50:]}")
    
    if not CLIENT_SECRET:
        print("\n❌ ОШИБКА: CLIENT_SECRET не найден в .env файле")
        print("   Пожалуйста, добавьте CLIENT_SECRET в backend/.env")
        return False
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print(f"\n🔄 Отправка запроса на {BASE_URL}/oauth2/access_token...")
            
            response = await client.post(
                f"{BASE_URL}/oauth2/access_token",
                json={
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "grant_type": "authorization_code",
                    "code": AUTH_CODE,
                    "redirect_uri": REDIRECT_URI
                },
                headers={
                    "Content-Type": "application/json"
                }
            )
            
            print(f"   Статус: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                print("\n✅ УСПЕШНО! Токены получены:")
                print(f"   Access Token: {data['access_token'][:30]}...{data['access_token'][-30:]}")
                print(f"   Refresh Token: {data['refresh_token'][:30]}...{data['refresh_token'][-30:]}")
                print(f"   Expires In: {data['expires_in']} секунд ({data['expires_in'] // 3600} часов)")
                
                # Сохранение токенов
                tokens_data = {
                    "access_token": data['access_token'],
                    "refresh_token": data['refresh_token'],
                    "expires_in": data['expires_in'],
                    "token_type": data.get('token_type', 'Bearer'),
                    "expires_at": (datetime.now() + timedelta(seconds=data['expires_in'])).isoformat(),
                    "created_at": datetime.now().isoformat()
                }
                
                tokens_path = os.path.join(os.path.dirname(__file__), 'tokens.json')
                with open(tokens_path, 'w', encoding='utf-8') as f:
                    json.dump(tokens_data, f, indent=2, ensure_ascii=False)
                
                print(f"\n💾 Токены сохранены в: {tokens_path}")
                
                # Проверка .env файла
                print("\n🔍 Проверка .env файла...")
                env_content = []
                env_exists = os.path.exists(env_path)
                
                if env_exists:
                    with open(env_path, 'r', encoding='utf-8') as f:
                        env_content = f.readlines()
                
                # Обновление/создание .env
                env_vars = {
                    'AMOCRM_BASE_DOMAIN': 'ibgpropertyhkt.amocrm.ru',
                    'AMOCRM_CLIENT_ID': CLIENT_ID,
                    'AMOCRM_CLIENT_SECRET': CLIENT_SECRET,
                    'AMOCRM_REDIRECT_URI': REDIRECT_URI
                }
                
                updated_env = []
                for key, value in env_vars.items():
                    found = False
                    for i, line in enumerate(env_content):
                        if line.startswith(f"{key}="):
                            updated_env.append(f"{key}={value}\n")
                            found = True
                            break
                    if not found:
                        updated_env.append(f"{key}={value}\n")
                
                # Добавить остальные строки из .env которые не обновлялись
                for line in env_content:
                    key = line.split('=')[0]
                    if key not in env_vars:
                        updated_env.append(line)
                
                with open(env_path, 'w', encoding='utf-8') as f:
                    f.writelines(updated_env)
                
                print(f"   ✅ .env обновлён: {env_path}")
                
                print("\n" + "=" * 60)
                print("🎉 НАСТРОЙКА ЗАВЕРШЕНА!")
                print("=" * 60)
                print("\n📊 Следующие шаги:")
                print("   1. Токены сохранены и готовы к использованию")
                print("   2. Можно запускать синхронизацию")
                print("   3. Backend автоматически будет обновлять токены")
                print("\n🚀 Запустите синхронизацию:")
                print("   http://localhost:8000/sync/quick")
                
                return True
                
            else:
                print(f"\n❌ ОШИБКА: {response.status_code}")
                print(f"   Ответ: {response.text}")
                return False
                
    except Exception as e:
        print(f"\n❌ ИСКЛЮЧЕНИЕ: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import asyncio
    asyncio.run(exchange_code_for_tokens())


# Простая инструкция: Загрузить проект на GitHub

## ⚠️ ВАЖНО: Я не могу создать репозиторий на GitHub за вас
Вам нужно сначала создать репозиторий на сайте GitHub.com вручную.

---

## Шаг 1: Создать репозиторий на GitHub (2 минуты)

1. Откройте в браузере: **https://github.com/new**
2. Войдите в свой аккаунт (если не вошли)
3. В поле **"Repository name"** введите: `таблицапро`
4. Выберите **Public** или **Private** (на ваше усмотрение)
5. **НЕ** ставьте галочки на:
   - ❌ Add a README file
   - ❌ Add .gitignore
   - ❌ Choose a license
6. Нажмите зеленую кнопку **"Create repository"**

---

## Шаг 2: Выполнить команды в PowerShell

Откройте PowerShell в папке проекта (Ctrl + ` в Cursor) и выполните:

### Команда 1: Настроить remote
```powershell
git remote remove origin
git remote add origin https://github.com/repeaeeee-ops/таблицапро.git
```

### Команда 2: Проверить настройку
```powershell
git remote -v
```
Должны увидеть две строки с `repeaeeee-ops/таблицапро.git`

### Команда 3: Отправить код
```powershell
git push -u origin main
```

Если попросит логин/пароль:
- **Username:** `repeaeeee-ops`
- **Password:** Используйте **Personal Access Token** (не обычный пароль!)

---

## Если нужен Personal Access Token

1. Идите на: https://github.com/settings/tokens
2. Нажмите **"Generate new token" → "Generate new token (classic)"**
3. Название: `crm-platform-upload`
4. Выберите права: ✅ **repo** (достаточно)
5. Нажмите **"Generate token"**
6. **Скопируйте токен** (он показывается только один раз!)
7. Используйте этот токен как пароль при `git push`

---

## Все команды одной строкой (скопировать и вставить):

```powershell
git remote remove origin; git remote add origin https://github.com/repeaeeee-ops/таблицапро.git; git remote -v; git push -u origin main
```

---

## Если все еще не работает

Пришлите мне сообщение об ошибке, и я помогу исправить!


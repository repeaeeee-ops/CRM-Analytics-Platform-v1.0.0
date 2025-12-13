# 🚀 Как загрузить проект на GitHub (Простая инструкция)

## ✅ ЧТО УЖЕ СДЕЛАНО:
- ✅ Все файлы проекта сохранены в git (206 файлов)
- ✅ Созданы инструкции
- ✅ Создан автоматический скрипт

## 📋 ЧТО ВАМ НУЖНО СДЕЛАТЬ (2 шага):

### Шаг 1: Создать репозиторий на GitHub (2 минуты)

1. Откройте в браузере: **https://github.com/new**
2. Войдите в аккаунт `repeaeeee-ops` (если не вошли)
3. В поле **"Repository name"** напишите: `таблицапро`
4. Выберите **Public** или **Private**
5. **НЕ ставьте галочки** на README, .gitignore, license
6. Нажмите зеленую кнопку **"Create repository"**

### Шаг 2: Запустить скрипт и отправить код

#### Вариант А: Использовать скрипт (рекомендуется)

Откройте PowerShell в папке проекта и выполните:

```powershell
.\upload_to_github.ps1
git push -u origin main
```

#### Вариант Б: Выполнить команды вручную

```powershell
# Удалить старый remote
git remote remove origin

# Добавить новый remote
git remote add origin https://github.com/repeaeeee-ops/таблицапро.git

# Проверить настройки
git remote -v

# Отправить код
git push -u origin main
```

---

## 🔑 Если просит пароль при git push

GitHub больше не принимает обычные пароли. Нужен **Personal Access Token**:

1. Идите на: https://github.com/settings/tokens
2. Нажмите **"Generate new token" → "Generate new token (classic)"**
3. Название: `таблицапро-upload`
4. Права: выберите ✅ **repo**
5. Нажмите **"Generate token"** внизу
6. **Скопируйте токен** (показывается только один раз!)
7. При `git push` используйте:
   - **Username:** `repeaeeee-ops`
   - **Password:** вставьте скопированный токен

---

## ✅ Проверка после отправки

После успешной отправки ваш проект будет доступен по адресу:
**https://github.com/repeaeeee-ops/таблицапро**

---

## ❓ Если что-то не работает

Пришлите текст ошибки, и я помогу исправить!


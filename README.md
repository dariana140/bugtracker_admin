# Трекер ошибок — админ-панель (Flask + MySQL)

Практика ПМ.05. Предметная область: Bug/Issue-трекер.

## Быстрый запуск без команд
Установить Python (python.org, галочка Add to PATH), распаковать архив и дважды щёлкнуть по `START.bat`. Скрипт сам скачает MariaDB (MySQL); если не получится, переключится на SQLite.

## Запуск вручную (Windows, PowerShell)
1. `python -m venv .venv` и `.\.venv\Scripts\Activate.ps1`
2. `pip install -r requirements.txt`
3. Запустить MySQL (XAMPP) и создать базу:
   `mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS bugtracker DEFAULT CHARACTER SET utf8mb4;"`
4. Скопировать `.env.example` в `.env`, при необходимости поправить пароль.
5. `python seed.py` — создаст таблицы и тестовые данные.
6. `python app.py`, открыть http://127.0.0.1:5000/login

Вход: `admin` / `Admin123!` (администратор). `ivan` / `User123!` — обычный пользователь, видит ошибку 403.

## Структура
- `app.py` — создание приложения, обработчики ошибок, журнал в `logs/admin.log`
- `config.py` — настройки и `.env`
- `blueprints/admin/` — `models.py`, `forms.py`, `routes.py`
- `templates/`, `static/css/styles.css` — шаблоны Jinja2 и стили
- `seed.py` — тестовые данные

## Требования задания → где реализовано
- Аутентификация, роль администратора: `routes.py` (`login`, `admin_required`)
- Списки, поиск, фильтры, пагинация: `items`, `templates/admin/list.html`
- Создание, правка, удаление: `_edit`, `item_delete`
- Ошибки 400/403/404/500 и валидация форм: `app.py`, `forms.py`, `templates/errors/`
- CSRF: `CSRFProtect` + `form.hidden_tag()` / `csrf_token()`
- Журнал действий: таблица `action_log`, раздел «Журнал действий» и файл `logs/admin.log`

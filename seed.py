# seed.py — создаёт таблицы и заполняет базу тестовыми данными.
# Запуск:  python seed.py
import random

from sqlalchemy.engine import make_url

from app import create_app
from blueprints.admin import db
from blueprints.admin.models import Category, Issue, Project, User

app = create_app()

# Для MySQL/MariaDB сначала создаём саму базу данных, если её ещё нет.
url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
if url.get_backend_name() in ("mysql", "mariadb") and url.database:
    import pymysql
    conn = pymysql.connect(host=url.host or "127.0.0.1", port=url.port or 3306,
                           user=url.username, password=url.password or "",
                           autocommit=True)
    with conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{url.database}` "
                    "DEFAULT CHARACTER SET utf8mb4")
    conn.close()
    print("База данных", url.database, "готова.")

with app.app_context():
    db.create_all()
    if User.query.filter_by(login="admin").first():
        print("База уже заполнена, ничего не делаю.")
        raise SystemExit

    admin = User(login="admin", full_name="Администратор системы",
                 email="admin@example.com", role="admin", active=True)
    admin.set_password("Admin123!")
    ivan = User(login="ivan", full_name="Иван Петров",
                email="ivan@example.com", role="user", active=True)
    ivan.set_password("User123!")
    anna = User(login="anna", full_name="Анна Смирнова",
                email="anna@example.com", role="user", active=True)
    anna.set_password("User123!")
    projects = [Project(name="Мобильное приложение", description="Клиент для Android"),
                Project(name="Сайт компании", description="Публичный веб-сайт"),
                Project(name="Платёжный сервис", description="Приём и возвраты платежей")]
    categories = [Category(name=n) for n in
                  ["Интерфейс", "Производительность", "Безопасность", "Данные", "Совместимость"]]
    db.session.add_all([admin, ivan, anna] + projects + categories)
    db.session.commit()

    rnd = random.Random(42)
    titles = ["Не открывается форма входа", "Долго грузится список", "Неверный расчёт суммы",
              "Ошибка 500 при сохранении", "Кнопка не нажимается на телефоне",
              "Пропадает сессия", "Некорректная кодировка в отчёте", "Не приходит письмо"]
    statuses = ["Открыта", "В работе", "Закрыта"]
    priorities = ["Низкий", "Средний", "Высокий", "Критический"]
    users = [admin, ivan, anna]
    for i in range(1, 48):
        db.session.add(Issue(
            title=f"{rnd.choice(titles)} (#{i})",
            description="Описание ошибки и шаги воспроизведения.",
            status=rnd.choice(statuses), priority=rnd.choice(priorities),
            project_id=rnd.choice(projects).id, category_id=rnd.choice(categories).id,
            reporter_id=rnd.choice(users).id))
    db.session.commit()
    print("Готово: администратор admin / Admin123!, обычные пользователи ivan, anna / User123!")

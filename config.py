# config.py — настройки приложения
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret")
    # Если .env нет, приложение стартует на SQLite (только для быстрой проверки).
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///bugtracker.db")
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_TIME_LIMIT = 3600

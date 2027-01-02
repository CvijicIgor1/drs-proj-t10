import os
from datetime import timedelta
import re
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = re.sub(
        r"^postgres(ql)?://", "postgresql+psycopg2://", os.getenv("DATABASE_URL", "")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "60")))
    # Blokada posle tri neuspešne prijave. Kratka je da bi se lako proverila na odbrani.
    LOGIN_BLOCK_SECONDS = int(os.getenv("LOGIN_BLOCK_MINUTES", "1")) * 60

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CLIENT_URL = os.getenv("CLIENT_URL", "http://localhost:5173")
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024

    MAIL_SERVER = os.getenv("MAIL_SERVER")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "2525"))
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER")

    RQ_QUEUES = ("emails", "reports", "cleanup")

    WEATHER_API_URL = os.getenv("WEATHER_API_URL", "https://api.open-meteo.com/v1/forecast")
    # Prognoza (#26): keš 30 min, rezervna kopija 6 h, timeout povezivanja i odgovora u sekundama
    WEATHER_CACHE_SECONDS = int(os.getenv("WEATHER_CACHE_MINUTES", "30")) * 60
    WEATHER_BACKUP_SECONDS = int(os.getenv("WEATHER_BACKUP_HOURS", "6")) * 3600
    WEATHER_CONNECT_TIMEOUT = float(os.getenv("WEATHER_CONNECT_TIMEOUT", "3"))
    WEATHER_READ_TIMEOUT = float(os.getenv("WEATHER_READ_TIMEOUT", "5"))
    STORM_WIND_THRESHOLD_KMH = int(os.getenv("STORM_WIND_THRESHOLD_KMH", "60"))

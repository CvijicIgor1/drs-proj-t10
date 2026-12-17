import redis

from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from ..repositories.health import check_database

def check_services():
    result = {"database": True, "redis": True}

    try:
        check_database()
    except SQLAlchemyError:
        result["database"] = False

    try:
        with redis.Redis.from_url(
            current_app.config["REDIS_URL"],
            socket_connect_timeout = 2,
            socket_timeout = 2,
        ) as client:
            result["redis"] = bool(client.ping())
    except redis.exceptions.RedisError:
        result["redis"] = False

    return result
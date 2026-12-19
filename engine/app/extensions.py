import os
import redis
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_mail import Mail
from sqlalchemy import MetaData

convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata_obj = MetaData(naming_convention=convention)

db = SQLAlchemy(metadata=metadata_obj)
migrate = Migrate()
jwt = JWTManager()
socketio = SocketIO(async_mode="gevent")
mail = Mail()

redis_client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    decode_responses=True,
)

# RQ serializes jobs as bytes, so this connection must keep responses undecoded.
rq_redis = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


from flask_jwt_extended import decode_token
from flask_jwt_extended.exceptions import JWTDecodeError
from flask_socketio import join_room
from jwt.exceptions import InvalidTokenError

from app import socketio
from app.extensions import redis_client
from app.models import Role
from app.repositories.users import UserRepository

def register_events(socketio_instance):
    @socketio_instance.on('connect')
    def on_connect(auth):
        if not isinstance(auth, dict) or not auth.get("token"):
            return False

        try:
            claims = decode_token(auth["token"])
        except (JWTDecodeError, InvalidTokenError):
            return False

        jti = claims.get("jti")
        if not jti or redis_client.exists(f"jwt:blacklist:{jti}"):
            return False

        try:
            user_id = int(claims["sub"])
        except (KeyError, TypeError, ValueError):
            return False

        user = UserRepository().get(user_id)
        if user is None:
            return False

        join_room(f"user:{user_id}")
        if user.role is Role.ADMINISTRATOR:
            join_room("admins")

        return True


def notify_user(user_id, event, payload):
    socketio.emit(event, payload, to=f"user:{user_id}")

def notify_admins(event, payload):
    socketio.emit(event, payload, to="admins")

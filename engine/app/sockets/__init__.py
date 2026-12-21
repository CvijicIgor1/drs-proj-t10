from .events import register_events

def register_socket_events(socketio):
    register_events(socketio)
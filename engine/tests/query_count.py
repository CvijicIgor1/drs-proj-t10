from sqlalchemy import event

from app.extensions import db


def count_queries(callback):
    """Broj SQL naredbi koje callback pošalje bazi."""
    statements = []

    def before_execute(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db.engine, "before_cursor_execute", before_execute)
    try:
        callback()
    finally:
        event.remove(db.engine, "before_cursor_execute", before_execute)
    return len(statements)

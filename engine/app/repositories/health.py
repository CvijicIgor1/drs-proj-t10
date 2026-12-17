from sqlalchemy import text

from ..extensions import db


def check_database():
    with db.engine.connect() as connection:
        connection.execute(text("SELECT 1"))
from sqlalchemy import Enum


def db_enum(cls, name):
    return Enum(cls, name=name, native_enum=False, create_constraint=True,
                length=32, values_callable=lambda e: [m.value for m in e])
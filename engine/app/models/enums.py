from enum import StrEnum

from sqlalchemy import Enum


def db_enum(cls, name):
    return Enum(cls, name=name, native_enum=False, create_constraint=True,
                length=32, values_callable=lambda e: [m.value for m in e])


# --- Paket C: staze ---

class TrailType(StrEnum):
    KRUZNA = "kruzna"
    JEDNOSMERNA = "jednosmerna"
    USPON_NA_VRH = "uspon_na_vrh"
    GREBENSKA = "grebenska"
    UZ_REKU = "uz_reku"
    OSTALO = "ostalo"


class Difficulty(StrEnum):
    LAKA = "laka"
    SREDNJA = "srednja"
    ZAHTEVNA = "zahtevna"


class Season(StrEnum):
    PROLECE = "prolece"
    LETO = "leto"
    JESEN = "jesen"
    ZIMA = "zima"


class TimeOfDay(StrEnum):
    RANO_JUTRO = "rano_jutro"
    PREPODNE = "prepodne"
    POPODNE = "popodne"
    VECE = "vece"


# --- Paket C: dnevnik prelazaka i obaveštenja ---

class Weather(StrEnum):
    SUNCANO = "suncano"
    OBLACNO = "oblacno"
    KISA = "kisa"
    SNEG = "sneg"
    MAGLA = "magla"


class NotificationType(StrEnum):
    NOVI_PRELAZAK = "novi_prelazak"
    NEVREME = "nevreme"

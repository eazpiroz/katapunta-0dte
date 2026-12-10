"""Autoridad temporal única de Katapunta (10-dic-2026, GO socio: consolidar en vez de
seguir repitiendo esta lógica por separado en cada archivo).

Antes de este módulo había CUATRO copias de "¿a qué hora cierra hoy?":
  - calendario.py: CDMX con offset fijo (ET - 1h), medio día 12:00/16:00->15:00 CDMX
    (realmente 13:00/16:00 ET, pero mal calculado en invierno/verano por igual).
  - estructuras_cierre.py: ET correcto vía zoneinfo, pero con su propia constante de
    cierre estándar y su propia interfaz de "medio día" aislada.
  - tape_schwab.py (`vence()`): reusaba HOLI/EARLY de salud.py pero convertía ET->CDMX
    con el mismo offset fijo de 1h que calendario.py -- correcto en horario estándar de
    EE.UU. (nov-mar), INCORRECTO en horario de verano de EE.UU. (mar-nov), porque México
    no tiene horario de verano desde 2022 y la diferencia real cambia de 1h a 2h.
  - salud.py: sus propias listas HOLI/EARLY, usadas solo por sí mismo (correctas, pero
    una cuarta copia de las mismas fechas).

Esas cuatro fuentes podían (y hoy mismo casi lo hicieron) divergir en silencio. Este
módulo es la única fuente: fechas, cierre SPXW 0DTE confirmado contra la especificación
de Cboe (10-dic-2026, ver claude/correccion_session_calendar_2026-12-10.md en el
proyecto) y toda la aritmética de zona horaria vía zoneinfo (DST-aware, nunca un offset
fijo entre ET y CDMX).

Fuente de las fechas: NYSE/Cboe, calendario oficial publicado. Agregar aquí cada feriado
y medio día del año según se publiquen -- una fecha que falte se trata como sesión
completa normal (nunca se asume feriado/medio día sin estar en estas listas).
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
CDMX = ZoneInfo("America/Mexico_City")  # México sin horario de verano desde 2022: offset fijo real,
                                         # pero la DIFERENCIA con ET varía porque ET sí cambia -- por
                                         # eso toda conversión pasa por zoneinfo, nunca por un delta fijo.

# Mercado cerrado todo el día (NYSE/Cboe). Antes solo vivía en salud.py.
HOLI = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
        "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}

# Medio día / cierre anticipado. Unión de calendario.py (MEDIAS_SESIONES) + salud.py (EARLY) --
# eran casi la misma lista; se conserva la más amplia (incluye 2027-11-26, que calendario.py no tenía).
MEDIO_DIA = {"2026-11-27", "2026-12-24", "2027-11-26"}

# Cierre SPXW en el día de su propio vencimiento (0DTE): confirmado 10-dic-2026 contra
# https://www.cboe.com/tradable-products/sp-500/spx-options/spx-specifications --
# "Trading in SPXW options will ordinarily cease on the day of expiration, 4:00 pm ET"
# (1:00 pm ET en medio día). Distinto del cierre de SPX estándar (4:15 pm ET, no aplica
# a 0DTE) y del cierre de equities (4:00 pm ET, coincide con SPXW por coincidencia, no
# por ser la misma regla -- no reusar ese razonamiento para otro instrumento).
CIERRE_0DTE_ET = dt.time(16, 0)
CIERRE_MEDIO_DIA_ET = dt.time(13, 0)


def es_feriado(fecha: dt.date) -> bool:
    return fecha.weekday() >= 5 or fecha.isoformat() in HOLI


def es_medio_dia(fecha: dt.date) -> bool:
    return fecha.isoformat() in MEDIO_DIA


def es_habil(fecha: dt.date) -> bool:
    return not es_feriado(fecha)


def cierre_et(fecha: dt.date):
    """Hora ET de cierre de SPXW 0DTE para esa fecha, o None si el mercado no abre
    (fin de semana o feriado) -- abstención explícita, nunca un valor por defecto."""
    if es_feriado(fecha):
        return None
    return CIERRE_MEDIO_DIA_ET if es_medio_dia(fecha) else CIERRE_0DTE_ET


def cierre_cdmx(fecha: dt.date):
    """Hora CDMX de cierre (datetime.time, naive) para esa fecha, o None si no hay sesión.
    Conversión siempre vía zoneinfo (DST-aware del lado ET) -- nunca un offset fijo."""
    et_time = cierre_et(fecha)
    if et_time is None:
        return None
    et_dt = dt.datetime.combine(fecha, et_time, tzinfo=ET)
    return et_dt.astimezone(CDMX).timetz().replace(tzinfo=None)


def cierre_cdmx_minutos(fecha: dt.date):
    """Minuto del día en CDMX, o None si no hay sesión. Compatibilidad con el uso que
    ya existe en flightdeck_recolector.py (`fin = cierre_cdmx(t.date()) + 1`) y en
    tape_schwab.py (`cierre_min`)."""
    t = cierre_cdmx(fecha)
    return None if t is None else t.hour * 60 + t.minute

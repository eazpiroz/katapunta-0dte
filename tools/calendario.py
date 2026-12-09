"""Calendario bursátil NYSE/Cboe: feriados completos y sesiones cortas. Lo usan
el recolector, el bot de papel y tape_schwab.py.

Agregar aquí cada feriado (mercado cerrado todo el día) y cada media sesión del
año (día después de Acción de Gracias, Nochebuena, a veces 3 de julio), según
el calendario oficial publicado por NYSE (nyse.com/markets/hours-calendars).
Una fecha que falte en FERIADOS se trata como día hábil; una que falte en
MEDIAS_SESIONES, como sesión completa. Revisar y ampliar cada año.

9-dic-2026: antes solo existían las sesiones cortas; `vence()` en
tape_schwab.py solo saltaba fines de semana al elegir el siguiente día hábil
para el vencimiento 0DTE, así que un reinicio tras el cierre de un día previo
a un feriado (p. ej. Nochebuena) seleccionaba el feriado mismo (25-dic,
Navidad, mercado cerrado) en vez del siguiente día hábil real. FERIADOS y
es_habil() existen para que ese salto sea correcto.
"""

FERIADOS = {
    "2026-01-01",   # Año Nuevo
    "2026-01-19",   # Martin Luther King Jr.
    "2026-02-16",   # Washington's Birthday (Presidents' Day)
    "2026-04-03",   # Good Friday
    "2026-05-25",   # Memorial Day
    "2026-06-19",   # Juneteenth
    "2026-07-03",   # Independencia (observado; el 4 de julio cae sábado)
    "2026-09-07",   # Labor Day
    "2026-11-26",   # Acción de Gracias
    "2026-12-25",   # Navidad
}

MEDIAS_SESIONES = {
    "2026-11-27",   # viernes después de Acción de Gracias
    "2026-12-24",   # Nochebuena
}

CIERRE_CORTO = 12 * 60      # CDMX (13:00 ET)
CIERRE_NORMAL = 15 * 60     # CDMX (16:00 ET)


def es_feriado(fecha):
    return str(fecha)[:10] in FERIADOS


def media_sesion(fecha):
    return str(fecha)[:10] in MEDIAS_SESIONES


def es_habil(fecha_iso, weekday):
    """True si esa fecha (ISO) es día de mercado: no es fin de semana ni feriado."""
    return weekday < 5 and not es_feriado(fecha_iso)


def cierre_cdmx(fecha):
    """Minuto CDMX del cierre de la sesión de esa fecha."""
    return CIERRE_CORTO if media_sesion(fecha) else CIERRE_NORMAL

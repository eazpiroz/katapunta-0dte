"""Compatibilidad hacia atrás: desde el 10-dic-2026 (GO socio, consolidación de
autoridad temporal) la fuente única es calendario_mercado.py. Este módulo conserva el
mismo API público (`media_sesion`, `cierre_cdmx`, `MEDIAS_SESIONES`) para que ningún
sitio de uso existente (flightdeck_recolector.py) tenga que cambiar, pero ya no
mantiene su propia lista ni su propio cálculo -- delega siempre en calendario_mercado.

`MEDIAS_SESIONES` se conserva como alias de solo lectura (misma lista, ahora más
completa -- antes le faltaba 2027-11-26) por si algo externo la importa directamente.
`cierre_cdmx()` conserva su contrato previo: siempre un entero de minutos CDMX, nunca
None (este API nunca distinguió feriados -- un feriado se trata como sesión normal,
igual que antes; quien necesite abstención real por feriado usa
calendario_mercado.cierre_cdmx_minutos(), que sí devuelve None ese caso).
"""
import datetime as dt

from calendario_mercado import MEDIO_DIA as MEDIAS_SESIONES
from calendario_mercado import cierre_cdmx_minutos as _cierre_cdmx_minutos

# Fallback literal (solo se usa si cierre_cdmx() recibe un feriado -- este API nunca
# distinguió feriados, igual que antes de esta consolidación). Valor idéntico al que
# tenía calendario.py originalmente (15*60 = 16:00 ET en horario estándar); no se
# deriva de calendario_mercado porque ese cálculo requiere una fecha no feriada.
CIERRE_CORTO = 12 * 60      # back-compat (valor previo; ver calendario_mercado para DST real)
CIERRE_NORMAL = 15 * 60     # back-compat (valor previo; ver calendario_mercado para DST real)


def _a_fecha(fecha):
    return fecha if isinstance(fecha, dt.date) else dt.date.fromisoformat(str(fecha)[:10])


def media_sesion(fecha):
    return str(fecha)[:10] in MEDIAS_SESIONES


def cierre_cdmx(fecha):
    """Minuto CDMX del cierre de la sesión de esa fecha (DST-aware vía calendario_mercado).
    Nunca None: en feriado devuelve el valor de sesión normal, igual que antes."""
    m = _cierre_cdmx_minutos(_a_fecha(fecha))
    return m if m is not None else CIERRE_NORMAL

"""Contratos de integración versionados y verificables (10-dic-2026, GO socio: paso 3/3
de la consolidación -- "no quiero seguir resolviendo esto en vivo durante un incidente").

Cada función de este módulo es la MISMA validación que ya exige el lado consumidor
(hoy, index.html), portada a Python, para poder probarla en el repo ANTES de publicar
un cambio -- en vez de re-derivarla a mano leyendo JS minificado durante un incidente,
como pasó hoy con `session_calendar` (tres rondas de ida y vuelta por un detalle que
una prueba automática habría atrapado en segundos).

Regla de este archivo: cada validador cita, en su docstring, la fuente exacta del lado
consumidor que replica (archivo + línea, o fecha de verificación) y de dónde viene el
valor exigido. Si el lado consumidor cambia, este archivo se vuelve el primer lugar a
actualizar -- y `test_contratos.py` falla ruidosamente si alguien lo olvida.

Alcance: solo contratos del lado de Flight Deck (lo que yo publico, lo que index.html
consume). El contrato de Classic/State (GEXBOT, dominio de 00) NO se declara aquí
unilateralmente -- repetir para esa frontera el mismo error que casi se comete hoy con
el calendario (una autoridad inventada sin que el otro lado la confirme) sería crear
una segunda autoridad en vez de evitarla. Ese contrato se propone y se acuerda con 00,
no se impone desde este archivo.
"""
from __future__ import annotations

import re
from typing import Any


def session_calendar_valido(sc: Any, hoy: str) -> bool:
    """Réplica exacta de `window.scValido()` en index.html (línea ~924, contrato
    original de 00 del 3-dic-2026, verificado contra el código en producción el
    10-dic-2026 antes de este commit):

        window.scValido = function (sc, hoy) {
          if (!sc || typeof sc !== 'object') return false;
          const claves = Object.keys(sc).sort().join(',');
          if (claves !== 'close_time,session_date,source,timezone') return false;
          if (sc.session_date !== hoy) return false;
          if (!/^\\d{2}:\\d{2}$/.test(sc.close_time || '')) return false;
          if (sc.timezone !== 'America/New_York') return false;
          if (sc.source !== 'https://www.cboe.com/about/hours/us-options/') return false;
          return true;
        };

    Si index.html cambia esta función, este validador debe actualizarse en el MISMO
    cambio -- de lo contrario deja de ser una réplica fiel y pierde su propósito.
    """
    if not isinstance(sc, dict):
        return False
    claves = ",".join(sorted(sc.keys()))
    if claves != "close_time,session_date,source,timezone":
        return False
    if sc.get("session_date") != hoy:
        return False
    if not re.match(r"^\d{2}:\d{2}$", sc.get("close_time") or ""):
        return False
    if sc.get("timezone") != "America/New_York":
        return False
    if sc.get("source") != "https://www.cboe.com/about/hours/us-options/":
        return False
    return True


def construir_session_calendar(fecha):
    """Construye el objeto session_calendar exactamente como lo hace cycle() en
    flightdeck_recolector.py (10-dic-2026) -- usado por test_contratos.py para
    verificar, sin desplegar nada, que lo que el recolector publicaría hoy pasaría
    la validación del frontend. Si alguno de los dos archivos cambia sin el otro,
    esta función es el primer lugar donde debe reflejarse el cambio."""
    import estructuras_cierre as EC
    from calendario_mercado import es_medio_dia
    import datetime as dt

    def _half_day(f):
        return dt.time(13, 0) if es_medio_dia(f) else None

    cierre = EC.hora_cierre_efectiva(fecha, _half_day, calendario_disponible=True)
    if cierre is None:
        return None
    return {
        "close_time": cierre.cierre_et.strftime("%H:%M"),
        "session_date": fecha.isoformat(),
        "source": "https://www.cboe.com/about/hours/us-options/",
        "timezone": "America/New_York",
    }

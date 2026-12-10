#!/usr/bin/env python3
"""Prueba del contrato session_calendar (Flight Deck <-> index.html). 10-dic-2026,
GO socio: paso 3/3 de la consolidación ("contratos de integración versionados y
verificables"). Corre antes de cualquier cambio que toque calendario_mercado.py,
estructuras_cierre.py o el publicador de session_calendar en flightdeck_recolector.py
-- reemplaza la verificación manual que hice hoy a mano (leer index.html, replicar
scValido() a mano) por algo repetible.

No toca producción, no consulta Schwab/Gexbot, no requiere credenciales.

    python tools/test_contratos.py
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contratos as K  # noqa: E402

_ok = 0
_total = 0


def check(nombre, cond):
    global _ok, _total
    _total += 1
    print(("[OK] " if cond else "[FAIL] ") + nombre)
    if cond:
        _ok += 1
    else:
        raise SystemExit(f"FALLÓ: {nombre}")


def main():
    # Caso 1: lo que el recolector construiría HOY debe validar.
    hoy = dt.date(2026, 12, 10)
    sc = K.construir_session_calendar(hoy)
    check("día normal: construido y válido", sc is not None and K.session_calendar_valido(sc, hoy.isoformat()))
    check("día normal: close_time 16:00 (SPXW 0DTE)", sc["close_time"] == "16:00")

    # Caso 2: medio día.
    md = dt.date(2026, 11, 27)
    sc_md = K.construir_session_calendar(md)
    check("medio día: válido", K.session_calendar_valido(sc_md, md.isoformat()))
    check("medio día: close_time 13:00", sc_md["close_time"] == "13:00")

    # Caso 3: feriado completo -> abstención (None), nunca un objeto inválido publicado.
    nav = dt.date(2026, 12, 25)
    sc_nav = K.construir_session_calendar(nav)
    check("feriado: abstención (None), nunca se publica basura", sc_nav is None)

    # Caso 4: el validador rechaza variaciones de forma -- claves de más/menos,
    # tipos equivocados, fecha de sesión distinta, fuente no acreditada.
    base = {"close_time": "16:00", "session_date": "2026-12-10",
            "source": "https://www.cboe.com/about/hours/us-options/", "timezone": "America/New_York"}
    check("rechaza clave extra", not K.session_calendar_valido(dict(base, extra=1), "2026-12-10"))
    faltante = dict(base); del faltante["source"]
    check("rechaza clave faltante", not K.session_calendar_valido(faltante, "2026-12-10"))
    check("rechaza session_date distinta de hoy", not K.session_calendar_valido(base, "2026-12-11"))
    check("rechaza close_time con formato inválido", not K.session_calendar_valido(dict(base, close_time="4pm"), "2026-12-10"))
    check("rechaza timezone distinta", not K.session_calendar_valido(dict(base, timezone="America/Mexico_City"), "2026-12-10"))
    check("rechaza source distinta (p. ej. la página de especificaciones, aunque sea más precisa)",
          not K.session_calendar_valido(dict(base, source="https://www.cboe.com/tradable-products/sp-500/spx-options/spx-specifications"), "2026-12-10"))
    check("rechaza None", not K.session_calendar_valido(None, "2026-12-10"))
    check("acepta exactamente el caso válido", K.session_calendar_valido(base, "2026-12-10"))

    print(f"\n{_ok}/{_total} pruebas OK")


if __name__ == "__main__":
    main()

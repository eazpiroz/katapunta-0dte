"""Alarma de salud de Katapunta: avisa al celular (solo a tu tema de ntfy) si algo se cae.

Lo corre el Programador de tareas cada 10 min, lunes a viernes. Revisa:
  1. Sesión de Schwab: avisa cuando faltan menos de 30 h para que venza (hay que hacer --login).
  2. Recolector: en sesión (9:31–16:00 ET), si el historial de hoy lleva más de 5 min sin escribir.
  3. Bot de papel: en sesión, si no está corriendo (su candado local está libre).
  4. Pre-market: desde las 9:20 ET, si el reporte de hoy no se publicó.

Cada problema avisa como máximo una vez por hora. No lee ni manda órdenes; no imprime llaves.

    python salud.py            → revisa y avisa
    python salud.py --probar   → solo imprime lo que ve, sin mandar avisos
"""
import datetime as dt
import json
import os
import socket
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ESTADO = HERE / "salud_estado.json"
HOLI = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
        "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}
EARLY = {"2026-11-27", "2026-12-24", "2027-11-26"}


def ahora_et():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))


def relanzar_bot():
    """Levanta el bot de papel en su propia consola, igual que iniciar_papel.bat
    (python papel_bot.py, en esta misma carpeta) pero sin bloquear salud.py mientras
    el bot sigue corriendo. Devuelve True si pudo lanzar el proceso (no garantiza que
    el bot se quede arriba -- eso lo confirma la siguiente revisión, 10 min después)."""
    import subprocess
    try:
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)  # 0 en no-Windows: no aplica aquí, pero no truena
        subprocess.Popen([sys.executable, str(HERE / "papel_bot.py")], cwd=str(HERE), creationflags=flags)
        return True
    except Exception:
        return False


def revisar(est, simular=False):
    t = ahora_et()
    hoy, m = t.date().isoformat(), t.hour * 60 + t.minute
    habil = t.weekday() < 5 and hoy not in HOLI
    cierre = 13 * 60 if hoy in EARLY else 16 * 60
    sesion = habil and 9 * 60 + 31 <= m < cierre
    problemas = []

    # 1 · sesión de Schwab
    try:
        import flightdeck_recolector as R
        c = R.jload(R.SCHWAB)
        horas = (c.get("refresh_exp", 0) - time.time()) / 3600
        if horas < 30:
            cuando = "ya venció" if horas <= 0 else f"vence en {horas:.0f} h"
            problemas.append(("schwab", f"La sesión de Schwab {cuando}. En la carpeta API: python schwab_prueba.py --login"))
    except Exception as e:
        problemas.append(("schwab", f"No pude revisar la sesión de Schwab: {type(e).__name__}"))

    if sesion:
        # 2 · recolector
        f = HERE / "historial" / f"{hoy}.jsonl"
        edad = (time.time() - f.stat().st_mtime) / 60 if f.exists() else None
        if edad is None or edad > 5:
            problemas.append(("recolector", "El recolector no ha escrito datos en "
                              + ("todo el día" if edad is None else f"{edad:.0f} min")
                              + ". Revisa su ventana (puede estar pidiendo el login de Schwab)."))
        # 3 · bot de papel (su candado es un puerto local ocupado mientras corre)
        # P0 (9-dic, GO socio -- autonomía de arranque y recuperación): antes solo avisaba que
        # estaba caído; ahora intenta relanzarlo él mismo (mismo arranque que iniciar_papel.bat:
        # python papel_bot.py, en esta misma carpeta -- `HERE`, igual que el resto de este archivo
        # ya usa para historial/ESTADO/el propio import de papel_bot). Tope de 3 intentos por día,
        # guardado en el MISMO `est`/`salud_estado.json` que ya existía para el límite de avisos
        # (sin archivo nuevo) -- evita un ciclo de relanzamiento silencioso si algo de fondo está
        # roto (p. ej. falta login de Schwab); al llegar al tope, deja de relanzar y SÍ avisa (
        # mismo canal de siempre, mismo límite de una alerta por hora). `--probar` (`simular`)
        # queda de solo lectura, como documenta el encabezado: ni relanza ni escribe estado.
        # No toca `papel_bot.py` ni su candado -- solo usa la misma señal (puerto libre) que ya
        # existía para decidir cuándo intentar.
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", 47321))
            s.close()
            if simular:
                problemas.append(("bot", "El bot de papel no está corriendo. (--probar: no se intenta relanzar ni se guarda estado.)"))
            else:
                if est.get("bot_dia") != hoy:
                    est["bot_dia"], est["bot_intentos"] = hoy, 0
                if est.get("bot_intentos", 0) < 3:
                    ok = relanzar_bot()
                    est["bot_intentos"] = est.get("bot_intentos", 0) + 1
                    if not ok:
                        problemas.append(("bot", "El bot de papel no está corriendo y no pude relanzarlo "
                                          f"(intento {est['bot_intentos']}/3). Ábrelo con iniciar_papel.bat."))
                else:
                    problemas.append(("bot", "El bot de papel sigue caído tras 3 intentos de relanzarlo hoy. "
                                      "Revísalo a mano con iniciar_papel.bat (puede faltar el login de Schwab u otro error de fondo)."))
        except OSError:
            s.close()

    # 4 · pre-market
    if habil and 9 * 60 + 20 <= m < cierre:
        try:
            j = json.loads(urllib.request.urlopen("https://premarket.katapunta.com/premarket.json?t=%d" % time.time(), timeout=15).read())
            if j.get("fecha") != hoy:
                problemas.append(("premarket", f"El reporte Pre-market de hoy no se ha publicado (el último es del {j.get('fecha')})."))
        except Exception as e:
            problemas.append(("premarket", f"No pude leer el Pre-market: {type(e).__name__}"))
    return t, problemas


def main():
    # P0 (9-dic): `est` se carga ANTES de revisar (antes se cargaba después, cuando `revisar()`
    # no necesitaba tocar estado) porque ahora `revisar()` también guarda ahí el conteo de
    # relanzamientos del bot -- un solo archivo, una sola lectura/escritura, igual que antes.
    simular = "--probar" in sys.argv
    if simular:
        est = {}  # --probar no toca el archivo de estado, ni para leer ni para escribir
    else:
        try:
            est = json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception:
            est = {}
    t, problemas = revisar(est, simular=simular)
    if simular:
        print(f"{t:%Y-%m-%d %H:%M} ET · " + ("todo bien" if not problemas else f"{len(problemas)} aviso(s)"))
        for k, txt in problemas:
            print(f"  [{k}] {txt}")
        return
    nuevos = [(k, txt) for k, txt in problemas if time.time() - est.get(k, 0) > 3600]
    if nuevos:
        import papel_bot as P
        for k, txt in nuevos:
            P.mandar_yo(f"KATAPUNTA · Revisar {k}", txt, ["warning"], 5)
            est[k] = time.time()
    # se guarda siempre que no sea --probar (no solo cuando hay avisos nuevos): el conteo de
    # relanzamientos del bot (`bot_dia`/`bot_intentos`) puede haber cambiado aunque ningún
    # problema haya cruzado el límite de una alerta por hora.
    ESTADO.write_text(json.dumps(est), encoding="utf-8")


if __name__ == "__main__":
    main()

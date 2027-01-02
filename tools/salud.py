"""Vigilante único de Katapunta (PC): avisa al celular (solo a tu tema de ntfy) si algo
se cae, y relanza lo que es seguro relanzar.

Lo corre el Programador de tareas cada 10 min, lunes a viernes. Revisa:
  1. Sesión de Schwab: avisa cuando faltan menos de 30 h para que venza (hay que hacer --login).
  2. Recolector: en sesión, si el historial de hoy lleva más de 5 min sin escribir Y no hay
     ningún proceso `flightdeck_recolector.py` corriendo -> lo relanza solo (tope 3/día).
     Si el archivo está viejo pero el proceso SÍ existe (colgado, no muerto), solo avisa --
     nunca mata ni relanza un proceso que sigue vivo (riesgo de duplicado).
  3. Tape: en sesión, mismo criterio sobre `historial/spot_stream.json` y `tape_schwab.py`.
  4. Bot de papel: en sesión, si no está corriendo (su candado local está libre) -> lo
     relanza solo (tope 3/día).
  5. Pre-market: desde las 9:20 ET, si el reporte de hoy no se publicó.

10-dic (GO socio, consolidación -- "vigilante único" en vez de una lógica de
recuperación distinta por proceso): recolector/Tape/Bot de papel comparten ahora el
mismo mecanismo de tope de intentos (`_intentar_relanzar`) y el mismo lanzador
(`_lanzar`, antes `relanzar_bot` a secas). La señal de "¿sigue vivo?" para
recolector/Tape es nueva (antes ninguno de los dos se relanzaba solo) y usa
Get-CimInstance Win32_Process -- el mismo mecanismo que ya usa, en producción,
iniciar_katapunta.bat para no abrir un recolector duplicado; aquí se reusa en vez de
inventar un detector nuevo. Cada relanzo usa el comando propio del proceso
(`python flightdeck_recolector.py` / `python tape_schwab.py`), nunca el .bat
compuesto -- relanzar vía iniciar_recolector.bat duplicaría Tape si solo el
recolector murió (ese .bat abre los dos juntos). 2-ene: el nuevo iniciar_recolector.py
(lanzador único del Scheduler) tiene el mismo problema -- sigue lanzando recolector y
Tape juntos como "dos hijos" de una sola corrida por sesión -- y además exige correr
directamente bajo el Task Scheduler (valida la cadena de procesos padre y rechaza
cualquier ancestro python/powershell/cmd de por medio); salud.py, al ser él mismo un
proceso python relanzado por su propia tarea, nunca pasaría esa validación. Por eso
el relanzamiento individual directo (este archivo) sigue siendo el mecanismo correcto
para recolector/Tape -- no se cambia a invocar iniciar_recolector.py. Lo que sí se
corrigió el 2-ene: el detector de "¿sigue vivo?" se encontraba siempre a sí mismo
(ver _proceso_vivo), y no se consultaba el STOP compartido antes de relanzar (ver
_stop_compartido_activo) -- ambos hallazgos de la transferencia técnica de 07,
validados aquí contra el código real antes de aplicarlos.

Cada problema avisa como máximo una vez por hora. No lee ni manda órdenes; no imprime llaves.

    python salud.py            → revisa, relanza lo seguro y avisa
    python salud.py --probar   → solo imprime lo que ve, sin relanzar nada ni guardar estado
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
# 10-dic (GO socio, consolidación de autoridad temporal): HOLI/EARLY ya no viven aquí
# por separado -- se importan de calendario_mercado.py (única fuente; antes esta lista
# y la de calendario.py podían divergir en silencio, como casi pasó hoy mismo).
from calendario_mercado import HOLI, MEDIO_DIA as EARLY, CIERRE_0DTE_ET, CIERRE_MEDIO_DIA_ET

_CIERRE_NORMAL_MIN = CIERRE_0DTE_ET.hour * 60 + CIERRE_0DTE_ET.minute
_CIERRE_MEDIO_DIA_MIN = CIERRE_MEDIO_DIA_ET.hour * 60 + CIERRE_MEDIO_DIA_ET.minute


def ahora_et():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        return dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))


def _lanzar(comando, cwd=HERE):
    """Levanta `comando` en su propia consola, sin bloquear salud.py mientras el
    proceso sigue corriendo. Devuelve True si pudo lanzarlo (no garantiza que se
    quede arriba -- eso lo confirma la siguiente revisión, 10 min después). Mismo
    mecanismo que ya usaba relanzar_bot(), ahora compartido por los tres procesos."""
    import subprocess
    try:
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)  # 0 en no-Windows: no aplica aquí, pero no truena
        subprocess.Popen(comando, cwd=str(cwd), creationflags=flags)
        return True
    except Exception:
        return False


def relanzar_bot():
    """Compatibilidad: arranque del Bot de papel, igual que iniciar_papel.bat."""
    return _lanzar([sys.executable, str(HERE / "papel_bot.py")])


def _proceso_vivo(patron):
    """True/False si existe/no existe un proceso de Windows cuya línea de comando
    contiene `patron`; None si no se pudo determinar (nunca se actúa sobre None --
    ante la duda, no se relanza nada). Mismo mecanismo que ya usa, en producción,
    iniciar_katapunta.bat (Get-CimInstance Win32_Process) para no abrir un recolector
    duplicado -- se reusa aquí, no se inventa un detector nuevo.

    2-ene (hallazgo de 07, validado por Claude contra el código real): el patrón de
    búsqueda (p.ej. "flightdeck_recolector.py") viaja como texto dentro del propio
    argumento -Command de ESTE powershell.exe, así que su CommandLine también hace
    match -- el proceso se encontraba siempre "vivo" a sí mismo. Con recolector/Tape
    realmente caídos, esto hacía que nunca se relanzaran (se reportaba "colgado, no
    caído" con el único proceso vivo siendo la propia consulta). Se excluye $PID
    (la sesión de PowerShell que corre esta misma consulta) del filtro."""
    import subprocess
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "if (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*%s*' -and $_.ProcessId -ne $PID }) "
             "{ exit 1 } else { exit 0 }" % patron],
            timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return r.returncode == 1
    except Exception:
        return None


def _stop_compartido_activo():
    """True si hay un STOP-*.json de primer nivel en la raíz compartida de incidente
    (la misma que usa iniciar_recolector.py); True también si la raíz no existe o no
    se puede leer (fail-closed: ante la duda, no se relanza nada). 2-ene: salud.py
    nunca consultaba este STOP antes de relanzar recolector/Tape -- podía relanzar
    encima de una parada compartida vigente. Solo lectura, nunca se crea ni se borra
    ningún STOP desde aquí."""
    try:
        raiz = Path(os.environ["LOCALAPPDATA"]) / "Katapunta-Incident" / "stabilization-P0-20261231"
        if raiz.is_symlink() or not raiz.is_dir():
            return True
        with os.scandir(raiz) as entradas:
            return any(e.name.startswith("STOP-") and e.name.endswith(".json") for e in entradas)
    except Exception:
        return True


def _intentar_relanzar(est, clave, hoy, comando, cwd=HERE, tope=3):
    """Tope de `tope` intentos de relanzamiento por día de sesión para `clave`,
    guardado en el mismo `est`/salud_estado.json que ya usaba el Bot de papel
    (`<clave>_dia`/`<clave>_intentos`). Devuelve (lanzado, intento_num, agotado)."""
    dia_k, int_k = f"{clave}_dia", f"{clave}_intentos"
    if est.get(dia_k) != hoy:
        est[dia_k], est[int_k] = hoy, 0
    if est.get(int_k, 0) >= tope:
        return False, est.get(int_k, 0), True
    ok = _lanzar(comando, cwd)
    est[int_k] = est.get(int_k, 0) + 1
    return ok, est[int_k], False


def revisar(est, simular=False):
    t = ahora_et()
    hoy, m = t.date().isoformat(), t.hour * 60 + t.minute
    habil = t.weekday() < 5 and hoy not in HOLI
    cierre = _CIERRE_MEDIO_DIA_MIN if hoy in EARLY else _CIERRE_NORMAL_MIN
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
        # 2 · recolector -- 10-dic: ahora puede relanzarse solo, pero SOLO si el archivo
        # está viejo Y no hay ningún proceso vivo (nunca relanza encima de uno colgado).
        f = HERE / "historial" / f"{hoy}.jsonl"
        edad = (time.time() - f.stat().st_mtime) / 60 if f.exists() else None
        if edad is None or edad > 5:
            vivo = None if simular else _proceso_vivo("flightdeck_recolector.py")
            viejo_txt = "todo el día" if edad is None else f"{edad:.0f} min"
            if simular:
                problemas.append(("recolector", f"El recolector no ha escrito datos en {viejo_txt}. "
                                  "(--probar: no se verifica el proceso ni se relanza nada.)"))
            elif vivo:
                problemas.append(("recolector", f"El recolector no ha escrito datos en {viejo_txt}, "
                                  "pero el proceso sigue corriendo (colgado, no caído). "
                                  "No se relanza -- revísalo a mano (puede estar pidiendo el login de Schwab)."))
            elif vivo is None:
                problemas.append(("recolector", f"El recolector no ha escrito datos en {viejo_txt} "
                                  "y no pude confirmar si el proceso sigue vivo. Revísalo a mano."))
            elif _stop_compartido_activo():
                problemas.append(("recolector", f"El recolector no ha escrito datos en {viejo_txt} "
                                  "y hay un STOP compartido vigente -- no se relanza. Revísalo a mano."))
            else:
                ok, intento, agotado = _intentar_relanzar(est, "recolector", hoy,
                    [sys.executable, "flightdeck_recolector.py"])
                if agotado:
                    problemas.append(("recolector", "El recolector sigue caído tras 3 intentos de "
                                      "relanzarlo hoy. Revísalo a mano con iniciar_recolector.bat."))
                elif not ok:
                    problemas.append(("recolector", f"El recolector no está corriendo y no pude "
                                      f"relanzarlo (intento {intento}/3). Ábrelo con iniciar_recolector.bat."))

        # 3 · Tape -- mismo criterio que recolector, sobre spot_stream.json (su propio heartbeat:
        # lo escribe guardar_spx() en cada cotización del streaming).
        fs = HERE / "historial" / "spot_stream.json"
        edad_t = (time.time() - fs.stat().st_mtime) / 60 if fs.exists() else None
        if edad_t is None or edad_t > 3:
            vivo_t = None if simular else _proceso_vivo("tape_schwab.py")
            viejo_t_txt = "todo el día" if edad_t is None else f"{edad_t:.0f} min"
            if simular:
                problemas.append(("tape", f"El Tape no ha actualizado spot_stream.json en {viejo_t_txt}. "
                                  "(--probar: no se verifica el proceso ni se relanza nada.)"))
            elif vivo_t:
                problemas.append(("tape", f"El Tape no ha actualizado spot_stream.json en {viejo_t_txt}, "
                                  "pero el proceso sigue corriendo (colgado, no caído). No se relanza."))
            elif vivo_t is None:
                problemas.append(("tape", f"El Tape no ha actualizado spot_stream.json en {viejo_t_txt} "
                                  "y no pude confirmar si el proceso sigue vivo. Revísalo a mano."))
            elif _stop_compartido_activo():
                problemas.append(("tape", f"El Tape no ha actualizado spot_stream.json en {viejo_t_txt} "
                                  "y hay un STOP compartido vigente -- no se relanza. Revísalo a mano."))
            else:
                ok, intento, agotado = _intentar_relanzar(est, "tape", hoy,
                    [sys.executable, "tape_schwab.py"])
                if agotado:
                    problemas.append(("tape", "El Tape sigue caído tras 3 intentos de relanzarlo hoy. "
                                      "Ábrelo a mano con: python tape_schwab.py"))
                elif not ok:
                    problemas.append(("tape", f"El Tape no está corriendo y no pude relanzarlo "
                                      f"(intento {intento}/3). Ábrelo a mano con: python tape_schwab.py"))

        # 4 · bot de papel (su candado es un puerto local ocupado mientras corre).
        # P0 (9-dic, GO socio -- autonomía de arranque y recuperación); 10-dic: reescrito
        # sobre el mismo _intentar_relanzar()/tope de 3 que ahora comparten recolector/Tape --
        # mismo comportamiento externo de antes (mismas claves bot_dia/bot_intentos, mismo
        # tope, mismos textos de aviso).
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", 47321))
            s.close()
            if simular:
                problemas.append(("bot", "El bot de papel no está corriendo. (--probar: no se intenta relanzar ni se guarda estado.)"))
            else:
                ok, intento, agotado = _intentar_relanzar(est, "bot", hoy,
                    [sys.executable, str(HERE / "papel_bot.py")])
                if agotado:
                    problemas.append(("bot", "El bot de papel sigue caído tras 3 intentos de relanzarlo hoy. "
                                      "Revísalo a mano con iniciar_papel.bat (puede faltar el login de Schwab u otro error de fondo)."))
                elif not ok:
                    problemas.append(("bot", "El bot de papel no está corriendo y no pude relanzarlo "
                                      f"(intento {intento}/3). Ábrelo con iniciar_papel.bat."))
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

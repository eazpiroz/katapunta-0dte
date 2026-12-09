"""
Candidato de corrección — Estructuras después del cierre.
Preparado offline (3-dic-2026). NO desplegado. Ver
claude/candidato_correccion_estructuras_cierre_efectivo_2026-12-03.md
en el Proyecto para el diseño completo.

Piezas:
  - hora_cierre_efectiva(): DST-aware vía zoneinfo, con override de
    calendario inyectable (interfaz abstracta a la espera de que
    02 · Data Infrastructure confirme la fuente real del calendario
    compartido — hoy NO se mantiene tabla propia en producción, solo
    en este offline se usa un calendario de prueba para validar la
    lógica).
  - evaluar_estructuras(): aplica el candado de una sola vía (una vez
    cerradas, no se reabren en el mismo día de sesión, sin importar
    qué diga el reloj o la lógica de cierre en una lectura posterior).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from typing import Callable, Optional

ET = ZoneInfo("America/New_York")
CDMX = ZoneInfo("America/Mexico_City")

# Cierre estándar SPXW (no half-day): 16:00 ET.
CIERRE_ESTANDAR_ET = time(16, 0)


@dataclass(frozen=True)
class CierreEfectivo:
    cierre_et: time
    cierre_cdmx: time
    es_medio_dia: bool
    fuente: str  # "estandar" | "calendario_compartido_02"


CalendarioFn = Callable[[date], Optional[time]]
"""Firma de la función de calendario que debe proveer 02 (abstracta
por ahora). Dada una fecha, devuelve la hora ET de cierre si ese día
es un half-day/cierre anticipado publicado en el calendario
compartido, o None si ese día es un cierre estándar (16:00 ET) o si
el calendario simplemente no tiene una entrada especial para esa
fecha (NO es lo mismo que "calendario no disponible" — ver
calendario_invalido más abajo)."""


def hora_cierre_efectiva(
    fecha: date,
    calendario_half_day: CalendarioFn,
    calendario_disponible: bool = True,
) -> Optional[CierreEfectivo]:
    """Devuelve el cierre efectivo (ET y CDMX, con DST resuelto por
    zoneinfo) para la fecha dada, o None si el calendario no está
    disponible o devuelve algo inválido — abstención explícita, nunca
    un default silencioso."""
    if not calendario_disponible:
        return None

    try:
        cierre_et_time = calendario_half_day(fecha) or CIERRE_ESTANDAR_ET
    except Exception:
        # Cualquier fallo del calendario compartido de 02 es abstención,
        # no un fallback a 16:00 asumido a ciegas.
        return None

    if not isinstance(cierre_et_time, time):
        return None

    cierre_et_dt = datetime.combine(fecha, cierre_et_time, tzinfo=ET)
    cierre_cdmx_dt = cierre_et_dt.astimezone(CDMX)

    return CierreEfectivo(
        cierre_et=cierre_et_time,
        cierre_cdmx=cierre_cdmx_dt.timetz().replace(tzinfo=None),
        es_medio_dia=(cierre_et_time != CIERRE_ESTANDAR_ET),
        fuente="calendario_compartido_02",
    )


@dataclass
class EstadoEstructuras:
    cerradas_hoy: bool = False
    fecha_sesion: Optional[date] = None


def evaluar_estructuras(
    estado: EstadoEstructuras,
    ahora_cdmx: datetime,
    cierre: Optional[CierreEfectivo],
) -> tuple[str, EstadoEstructuras]:
    """Devuelve ('abiertas' | 'cerradas' | 'cierre_no_determinado',
    estado_actualizado).

    Reglas:
      - Candado de una sola vía: si ya se marcaron cerradas hoy, se
        quedan cerradas el resto del día de sesión, sin importar qué
        diga una lectura posterior (protege incluso contra un rollback
        mal sincronizado a mitad de sesión).
      - Reloj efectivo: se compara la hora ACTUAL (ahora_cdmx), nunca
        el timestamp de la última lectura publicada.
      - Abstención: si el calendario no fue válido para hoy, nunca se
        asume abierta ni cerrada.
    """
    hoy = ahora_cdmx.date()

    # Nuevo día de sesión: resetear el candado.
    if estado.fecha_sesion != hoy:
        estado = EstadoEstructuras(cerradas_hoy=False, fecha_sesion=hoy)

    if estado.cerradas_hoy:
        return "cerradas", estado

    if cierre is None:
        return "cierre_no_determinado", estado

    cierre_dt_cdmx = datetime.combine(hoy, cierre.cierre_cdmx, tzinfo=CDMX)
    if ahora_cdmx >= cierre_dt_cdmx:
        estado.cerradas_hoy = True
        return "cerradas", estado

    return "abiertas", estado

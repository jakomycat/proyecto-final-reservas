"""Backend simulado para desarrollar y demostrar la interfaz sin n8n (modo demo).

NO es la lógica de producción: imita el contrato v2 y las reglas del workflow real
(n8n/workflow.json) para probar la UI sin Sheets, Calendar ni Gmail:
    - conversar: extrae datos del texto, "consulta" mesas y reservas en memoria y,
      cuando tiene todo y hay mesa libre, devuelve una propuesta + evidencia;
    - confirmar: revalida la propuesta, rechaza choques de 2 h (antiduplicado) y
      devuelve la reserva con código RES-AAAAMMDD-n.
El estado vive en memoria del proceso; reiniciar_demo() lo borra.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from cliente import armar_resultado, propuesta_valida

DURACION_MIN = 120
INICIO_MIN, INICIO_MAX = 14 * 60, 21 * 60  # una reserva empieza entre 14:00 y 21:00

# Mesas de ejemplo con las columnas reales de la hoja Mesas.
_MESAS = [
    {"numero_mesa": 1, "capacidad": 2, "estado_mesa": "Disponible"},
    {"numero_mesa": 2, "capacidad": 2, "estado_mesa": "Disponible"},
    {"numero_mesa": 3, "capacidad": 4, "estado_mesa": "Disponible"},
    {"numero_mesa": 4, "capacidad": 4, "estado_mesa": "Disponible"},
    {"numero_mesa": 5, "capacidad": 6, "estado_mesa": "Disponible"},
]

_MEMORIA: dict[str, dict] = {}   # datos recordados por sessionId
_RESERVAS: list[dict] = []        # "hoja Reservas" de la demo
_CONTADOR = {"n": 0}

_DIAS = {"lunes": 0, "martes": 1, "miercoles": 2, "miércoles": 2, "jueves": 3,
         "viernes": 4, "sabado": 5, "sábado": 5, "domingo": 6}


def reiniciar_demo() -> None:
    _MEMORIA.clear()
    _RESERVAS.clear()
    _CONTADOR["n"] = 0


# --------------------------------------------------------------------------- #
# Extracción simple del texto (en producción la hace el modelo de lenguaje)   #
# --------------------------------------------------------------------------- #
def _extraer(texto: str, hoy: date) -> dict:
    datos = {}
    bajo = texto.lower()

    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", texto)
    if m:
        datos["correo"] = m.group(0).rstrip(".")

    m = (re.search(r"(\d+)\s*(?:personas|persona|pax|comensales)", bajo)
         or re.search(r"\b(?:para|somos)\s+(\d+)\b", bajo))
    if m:
        datos["personas"] = int(m.group(1))

    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", texto)
    if m:
        datos["fecha"] = m.group(1)
    elif "pasado mañana" in bajo or "pasado manana" in bajo:
        datos["fecha"] = (hoy + timedelta(days=2)).isoformat()
    elif "mañana" in bajo or "manana" in bajo:
        datos["fecha"] = (hoy + timedelta(days=1)).isoformat()
    elif re.search(r"\bhoy\b", bajo):
        datos["fecha"] = hoy.isoformat()
    else:
        for nombre_dia, num in _DIAS.items():
            if re.search(rf"\b{nombre_dia}\b", bajo):
                dias = (num - hoy.weekday()) % 7 or 7
                datos["fecha"] = (hoy + timedelta(days=dias)).isoformat()
                break

    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", texto)
    if m:
        datos["hora"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    else:
        m = re.search(r"\ba las\s+(\d{1,2})\b", bajo)
        if m:
            h = int(m.group(1))
            h = h + 12 if 1 <= h <= 9 else h  # "a las 8" en un restaurante de tarde = 20:00
            datos["hora"] = f"{h:02d}:00"

    m = re.search(r"(?i:me llamo|soy|a nombre de)\s+([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)?)",
                  texto)
    if m:
        datos["nombre"] = m.group(1)
    return datos


def _minutos(hora: str) -> int:
    h, m = hora.split(":")
    return int(h) * 60 + int(m)


def _ocupada(numero_mesa: int, fecha: str, hora: str) -> bool:
    inicio = _minutos(hora)
    for r in _RESERVAS:
        if r["numero_mesa"] == numero_mesa and r["fecha"] == fecha and r["estado"] != "Cancelada":
            otro = _minutos(r["hora"])
            if inicio < otro + DURACION_MIN and inicio + DURACION_MIN > otro:
                return True
    return False


def _evidencia(fecha: str) -> list[dict]:
    """Igual que el workflow: herramientas consultadas, sin datos personales."""
    del_dia = [{"numero_mesa": r["numero_mesa"], "fecha": r["fecha"], "hora": r["hora"],
                "estado": r["estado"]} for r in _RESERVAS if r["fecha"] == fecha]
    return [
        {"herramienta": "Consultar_Mesas", "entrada": None, "resultado": [dict(m) for m in _MESAS]},
        {"herramienta": "Consultar_Reservas", "entrada": {"fecha": fecha}, "resultado": del_dia},
    ]


# --------------------------------------------------------------------------- #
# Punto de entrada: mismo resultado que cliente.enviar_al_agente()            #
# --------------------------------------------------------------------------- #
def responder_demo(session_id: str, mensaje: str, confirmado: bool,
                   propuesta: dict | None = None, ahora: datetime | None = None) -> dict:
    ahora = ahora or datetime.now()
    peticion = {"sessionId": session_id, "chatInput": mensaje, "confirmado": confirmado}
    if propuesta is not None:
        peticion["propuesta"] = propuesta

    if confirmado is True:
        crudo = _confirmar(session_id, propuesta, ahora)
    else:
        crudo = _conversar(session_id, mensaje, ahora)
    return armar_resultado(peticion, 200, crudo)


def _conversar(session_id: str, mensaje: str, ahora: datetime) -> dict:
    mem = _MEMORIA.setdefault(session_id, {})
    bajo = mensaje.lower()

    if "cómo me llamo" in bajo or "como me llamo" in bajo:
        texto = (f"Te llamas {mem['nombre']}." if "nombre" in mem
                 else "Aún no me has dicho tu nombre.")
        return {"output": texto, "propuesta": None, "evidencia": []}

    mem.update(_extraer(mensaje, ahora.date()))

    faltan_consulta = [c for c in ("personas", "fecha", "hora") if c not in mem]
    if faltan_consulta:
        texto = ("Hola, soy el asistente de reservas (modo demo). Para revisar disponibilidad "
                 f"necesito: {', '.join(faltan_consulta)}.")
        return {"output": texto, "propuesta": None, "evidencia": []}

    inicio = datetime.fromisoformat(f"{mem['fecha']}T{mem['hora']}")
    if inicio <= ahora:
        mem.pop("hora", None)
        return {"output": "Esa fecha y hora ya pasaron. ¿Qué otra fecha u hora prefieres?",
                "propuesta": None, "evidencia": []}
    if not INICIO_MIN <= _minutos(mem["hora"]) <= INICIO_MAX:
        mem.pop("hora", None)
        return {"output": "Las reservas pueden empezar entre las 14:00 y las 21:00. ¿Qué hora prefieres?",
                "propuesta": None, "evidencia": []}

    evidencia = _evidencia(mem["fecha"])
    libres = sorted(
        (m for m in _MESAS
         if m["estado_mesa"] == "Disponible" and m["capacidad"] >= mem["personas"]
         and not _ocupada(m["numero_mesa"], mem["fecha"], mem["hora"])),
        key=lambda m: m["capacidad"],
    )
    if not libres:
        return {"output": (f"No hay mesas libres para {mem['personas']} personas el {mem['fecha']} "
                           f"a las {mem['hora']}. ¿Quieres probar otro horario?"),
                "propuesta": None, "evidencia": evidencia}

    mesa = libres[0]["numero_mesa"]
    faltan = [c for c in ("nombre", "correo") if c not in mem]
    if faltan:
        return {"output": (f"Tengo la mesa {mesa} libre para {mem['personas']} personas el "
                           f"{mem['fecha']} a las {mem['hora']}. Para preparar la reserva necesito: "
                           f"{' y '.join(faltan)}."),
                "propuesta": None, "evidencia": evidencia}

    propuesta = {"nombre": mem["nombre"], "correo": mem["correo"], "personas": mem["personas"],
                 "fecha": mem["fecha"], "hora": mem["hora"], "numero_mesa": mesa}
    texto = (f"Esta es tu reserva:\n\nNombre: {mem['nombre']}\nCorreo: {mem['correo']}\n"
             f"Personas: {mem['personas']}\nFecha: {mem['fecha']}\nHora: {mem['hora']}\n"
             f"Mesa: {mesa}\n\nRevisa los datos y confírmala.")
    return {"output": texto, "propuesta": propuesta, "evidencia": evidencia}


def _confirmar(session_id: str, p: dict | None, ahora: datetime) -> dict:
    """Mismos rechazos y mensajes que la rama de confirmación del workflow."""
    if not p:
        return {"output": "No se recibieron los datos de la reserva."}
    if not propuesta_valida(p):
        return {"output": "Los datos de la reserva son invalidos."}
    if datetime.fromisoformat(f"{p['fecha']}T{p['hora']}") <= ahora:
        return {"output": "La fecha u hora de la reserva no es valida."}
    mesa = next((m for m in _MESAS if m["numero_mesa"] == p["numero_mesa"]), None)
    if mesa is None:
        return {"output": "No se pudo identificar la mesa."}
    if mesa["estado_mesa"] != "Disponible":
        return {"output": "La mesa no esta disponible."}
    if mesa["capacidad"] < p["personas"]:
        return {"output": "La mesa no tiene capacidad suficiente."}
    if not INICIO_MIN <= _minutos(p["hora"]) <= INICIO_MAX:
        return {"output": "Horario fuera del servicio del restaurante."}
    if _ocupada(p["numero_mesa"], p["fecha"], p["hora"]):
        return {"output": "La mesa ya tiene una reserva en ese horario."}

    _CONTADOR["n"] += 1
    codigo = f"RES-{p['fecha'].replace('-', '')}-{_CONTADOR['n']}"
    reserva = dict(p, codigo=codigo, estado="Confirmada", calendar_event_id=f"demo-evento-{_CONTADOR['n']}",
                   estado_calendar="Creado", estado_correo="Enviado", session_id=session_id)
    _RESERVAS.append(reserva)
    _MEMORIA.pop(session_id, None)
    texto = (f"Tu reserva ha sido confirmada correctamente (modo demo).\n\nCodigo: {codigo}\n"
             f"Fecha: {p['fecha']}\nHora: {p['hora']}\nMesa: {p['numero_mesa']}\n"
             f"Personas: {p['personas']}")
    return {"output": texto, "reserva": {k: v for k, v in reserva.items() if k != "session_id"}}

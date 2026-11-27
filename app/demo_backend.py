"""Backend simulado para desarrollar la interfaz sin n8n (modo demo).

NO es la lógica de producción: solo imita el contrato del agente para que el
Integrante 3 construya y pruebe la UI antes de que el workflow esté listo.
Replica el contrato de skills/n8n-webhook-reservas/SKILL.md:
    entrada: sessionId, chatInput, confirmado
    salida:  {"ok", "output", "respuesta_cruda", "steps", ...}

Mantiene una memoria mínima por sessionId en un diccionario de módulo para
demostrar el criterio CA-1 (memoria) de forma local.
"""

from __future__ import annotations

import random
import re
import string

# Mesas de ejemplo (coinciden con la propuesta de SPEC §4.3).
_MESAS = [
    {"mesa": "Mesa 1", "capacidad": 2, "zona": "ventana"},
    {"mesa": "Mesa 2", "capacidad": 4, "zona": "interior"},
    {"mesa": "Mesa 3", "capacidad": 4, "zona": "interior"},
    {"mesa": "Mesa 4", "capacidad": 6, "zona": "terraza"},
    {"mesa": "Mesa 5", "capacidad": 6, "zona": "terraza"},
]

# Memoria por sesión (solo para la demo local).
_MEMORIA: dict[str, dict] = {}


def _codigo() -> str:
    return "RES-" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(4))


def _personas_desde_texto(texto: str) -> int | None:
    m = re.search(r"(\d+)\s*(persona|personas|pax|comensal)", texto.lower())
    if m:
        return int(m.group(1))
    m = re.search(r"\bpara\s+(\d+)\b", texto.lower())
    return int(m.group(1)) if m else None


def _mesas_libres(personas: int) -> list[dict]:
    # En demo no hay ocupación real: filtra por capacidad.
    return [m for m in _MESAS if m["capacidad"] >= personas]


def responder_demo(session_id: str, mensaje: str, confirmado: bool) -> dict:
    """Imita la respuesta del agente. Devuelve el mismo dict que enviar_al_agente()."""
    mem = _MEMORIA.setdefault(session_id, {})
    texto_low = mensaje.lower()

    personas = _personas_desde_texto(mensaje)
    if personas:
        mem["personas"] = personas

    # Guardar nombre si el usuario se presenta (para demostrar memoria).
    m_nombre = re.search(r"(?:me llamo|a nombre de|soy)\s+(\w+)", mensaje, re.IGNORECASE)
    if m_nombre:
        mem["nombre"] = m_nombre.group(1)

    steps = []

    # Escritura confirmada.
    if confirmado:
        codigo = _codigo()
        mem["codigo"] = codigo
        steps = [
            {"action": "generar_codigo_reserva", "result": codigo},
            {"action": "crear_reserva", "result": {"fila": 12, "estado": "confirmada"}},
            {"action": "crear_evento_calendar", "result": {"event_id": "demo_" + codigo.lower()}},
        ]
        nombre = mem.get("nombre", "cliente")
        output = (f"Reserva {codigo} confirmada a nombre de {nombre}. "
                  f"Evento creado en el calendario. ¡Te esperamos!")
        return _respuesta(output, confirmado, steps, codigo=codigo)

    # Pregunta de memoria ("¿cómo me llamo?").
    if "cómo me llamo" in texto_low or "como me llamo" in texto_low:
        if "nombre" in mem:
            output = f"Me dijiste que te llamas {mem['nombre']}."
        else:
            output = "Aún no me has dicho tu nombre."
        return _respuesta(output, confirmado, steps)

    # Consulta de disponibilidad (lectura con grounding simulada).
    if any(p in texto_low for p in ("mesa", "disponib", "reserv", "horario", "hay")):
        personas = mem.get("personas", personas or 2)
        libres = _mesas_libres(personas)
        steps = [{"action": "consultar_disponibilidad",
                  "input": {"personas": personas},
                  "result": [m["mesa"] for m in libres]}]
        if libres:
            lista = ", ".join(f"{m['mesa']} ({m['zona']})" for m in libres[:3])
            output = (f"Para {personas} personas hay mesas disponibles: {lista}. "
                      f"¿Confirmo la reserva? Necesito tu confirmación explícita.")
        else:
            output = (f"No hay mesas con capacidad para {personas} personas en ese turno. "
                      f"¿Quieres probar con otro turno o menos personas?")
        return _respuesta(output, confirmado, steps)

    # Saludo / fallback.
    output = ("Hola 👋 Soy el agente de reservas del restaurante (modo demo). "
              "Dime para cuántas personas, qué día y en qué turno quieres reservar "
              "(turnos: 14:00, 16:00, 18:00, 20:00).")
    return _respuesta(output, confirmado, steps)


def _respuesta(output: str, confirmado: bool, steps: list, codigo: str | None = None) -> dict:
    cruda = [{"output": output}]
    if steps:
        cruda[0]["intermediateSteps"] = steps
    res = {
        "ok": True,
        "peticion": {"sessionId": "(demo)", "chatInput": "(demo)", "confirmado": confirmado},
        "status": 200,
        "respuesta_cruda": cruda,
        "steps": steps or None,
        "output": output,
    }
    if codigo:
        res["codigo"] = codigo
    return res

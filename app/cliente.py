"""Cliente HTTP del contrato v2 con el agente (sin Streamlit, fácil de probar).

Contrato (skills/n8n-webhook-reservas/SKILL.md):
    Paso 1, conversar:
        {"sessionId", "chatInput", "confirmado": false}
        -> {"output", "propuesta": {...}|null, "evidencia": [...]}
    Paso 2, confirmar:
        {"sessionId", "chatInput", "confirmado": true, "propuesta": {...}}
        -> {"output", "reserva": {...}}     o solo {"output": motivo} si se rechaza

Todas las funciones devuelven el mismo "resultado" (dict) que consume la interfaz:
    ok, peticion, status, respuesta_cruda, output, propuesta, evidencia, reserva, error
"""

from __future__ import annotations

import re

import requests

URL_POR_DEFECTO = "http://n8n:5678/webhook/agente-reservas"
CAMPOS_PROPUESTA = ("nombre", "correo", "personas", "fecha", "hora", "numero_mesa")

_RE_CORREO = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RE_HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def normalizar(datos) -> dict:
    """La respuesta como dict: acepta {...} o [{...}] (toma el primer elemento)."""
    if isinstance(datos, list):
        return datos[0] if datos and isinstance(datos[0], dict) else {}
    return datos if isinstance(datos, dict) else {}


def propuesta_valida(p) -> bool:
    """Validación ligera en el cliente: misma forma que exige n8n antes de escribir."""
    if not isinstance(p, dict) or any(c not in p for c in CAMPOS_PROPUESTA):
        return False
    return (
        isinstance(p["nombre"], str) and bool(p["nombre"].strip())
        and isinstance(p["correo"], str) and bool(_RE_CORREO.match(p["correo"]))
        and isinstance(p["personas"], int) and not isinstance(p["personas"], bool) and p["personas"] > 0
        and isinstance(p["fecha"], str) and bool(_RE_FECHA.match(p["fecha"]))
        and isinstance(p["hora"], str) and bool(_RE_HORA.match(p["hora"]))
        and isinstance(p["numero_mesa"], int) and not isinstance(p["numero_mesa"], bool)
        and 1 <= p["numero_mesa"] <= 5
    )


def diagnostico(codigo: int, url: str) -> str:
    """Traduce un status != 200 a un consejo en español."""
    if codigo == 404:
        if "/webhook-test/" in url:
            return "La URL /webhook-test/ solo escucha con 'Execute workflow' abierto. Usa /webhook/."
        return "El workflow no está publicado o el 'path' no coincide. Publícalo en n8n."
    if codigo == 401:
        return ("Se usó la URL https://...app.github.dev desde dentro del Codespace. "
                "El código interno usa http://n8n:5678.")
    if codigo >= 500:
        return "Error dentro del workflow: revisa la pestaña Executions de n8n."
    return f"Respuesta inesperada del servidor (status {codigo})."


def armar_resultado(peticion: dict, status: int, crudo, url: str = "") -> dict:
    """Interpreta una respuesta del agente (real o demo) según el contrato v2."""
    datos = normalizar(crudo)
    output = datos.get("output")
    propuesta = datos.get("propuesta")
    reserva = datos.get("reserva")
    evidencia = datos.get("evidencia")

    resultado = {
        "ok": status == 200 and isinstance(output, str),
        "peticion": peticion,
        "status": status,
        "respuesta_cruda": crudo,
        "output": output if isinstance(output, str) else None,
        # Solo se ofrece confirmar una propuesta completa y bien formada.
        "propuesta": propuesta if propuesta_valida(propuesta) else None,
        "evidencia": evidencia if isinstance(evidencia, list) else [],
        # Solo hay reserva si n8n la devolvió con su código: si no, fue un rechazo.
        "reserva": reserva if isinstance(reserva, dict) and reserva.get("codigo") else None,
    }
    if status != 200:
        resultado["error"] = diagnostico(status, url)
    elif resultado["output"] is None:
        resultado["error"] = "El servidor respondió 200 pero sin el campo 'output': no cumple el contrato."
    return resultado


def enviar_al_agente(url: str, session_id: str, mensaje: str, confirmado: bool,
                     timeout: int, propuesta: dict | None = None) -> dict:
    """POST al webhook de n8n. Nunca lanza excepciones: los errores van en 'error'."""
    cuerpo = {"sessionId": session_id, "chatInput": mensaje, "confirmado": confirmado}
    if propuesta is not None:
        cuerpo["propuesta"] = propuesta
    try:
        r = requests.post(url, json=cuerpo, timeout=timeout)
    except requests.exceptions.ConnectionError:
        consejo = ("Desde el Codespace usa http://n8n:5678 (no localhost)."
                   if "localhost" in url else "¿Está n8n arriba? Revisa 'docker compose ps'.")
        return _error(cuerpo, f"No se pudo conectar con el agente en {url}. {consejo}")
    except requests.exceptions.Timeout:
        return _error(cuerpo, f"El agente no respondió en {timeout} s. Revisa Executions en n8n.")
    except requests.exceptions.RequestException as exc:
        return _error(cuerpo, f"Error de red: {exc}")

    try:
        crudo = r.json()
    except ValueError:
        crudo = r.text
    return armar_resultado(cuerpo, r.status_code, crudo, url)


def _error(cuerpo: dict, mensaje: str) -> dict:
    return {"ok": False, "peticion": cuerpo, "status": None, "respuesta_cruda": None,
            "output": None, "propuesta": None, "evidencia": [], "reserva": None,
            "error": mensaje}

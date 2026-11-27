"""Cliente Streamlit del agente de reservas (Grupo04_Reservas).

Cliente delgado: aquí viven la conversación, la confirmación explícita, el panel de
evidencia del grounding y la generación del comprobante en PDF. El razonamiento y la
persistencia (Sheets + Calendar) los hace n8n.

Contrato (ver skills/n8n-webhook-reservas/SKILL.md):
    POST {N8N_CHAT_URL}
    {"sessionId": str, "chatInput": str, "confirmado": bool}
    -> [{"output": str}]  o  {"output": str}   (+ "intermediateSteps" opcional)

Ejecutar:
    streamlit run app/app.py
Modo demo sin n8n (para desarrollar la UI):
    MODO_DEMO=1 streamlit run app/app.py   (o activar la casilla en la barra lateral)
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime

import requests
import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()  # lee app/.env si existe (ignorado por git)
except ImportError:  # python-dotenv es opcional
    pass

from comprobante import generar_comprobante_pdf
from demo_backend import responder_demo

URL_POR_DEFECTO = "http://n8n:5678/webhook/agente-reservas"
TIMEOUT_POR_DEFECTO = int(os.getenv("N8N_TIMEOUT_S", "120"))

TURNOS = ["14:00", "16:00", "18:00", "20:00"]


# --------------------------------------------------------------------------- #
# Contrato: enviar al agente y parsear la respuesta                           #
# --------------------------------------------------------------------------- #
def extraer_output(datos):
    """Texto del agente aceptando [{output}] o {output} (igual que probar_contrato.py)."""
    if isinstance(datos, list) and datos and isinstance(datos[0], dict):
        return datos[0].get("output")
    if isinstance(datos, dict):
        return datos.get("output")
    return None


def extraer_steps(datos):
    """Devuelve intermediateSteps si el AI Agent los incluye (panel de evidencia)."""
    if isinstance(datos, list) and datos and isinstance(datos[0], dict):
        return datos[0].get("intermediateSteps")
    if isinstance(datos, dict):
        return datos.get("intermediateSteps")
    return None


def diagnostico(codigo: int, url: str) -> str:
    """Traduce un status != 200 a un consejo en español (de la skill del contrato)."""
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


def enviar_al_agente(url: str, session_id: str, mensaje: str, confirmado: bool,
                     timeout: int) -> dict:
    """POST al webhook. Devuelve dict con ok, output, respuesta_cruda, steps y error."""
    cuerpo = {"sessionId": session_id, "chatInput": mensaje, "confirmado": confirmado}
    try:
        r = requests.post(url, json=cuerpo, timeout=timeout)
    except requests.exceptions.ConnectionError:
        consejo = ("Desde el Codespace usa http://n8n:5678 (no localhost)."
                   if "localhost" in url else "¿Está n8n arriba? Revisa 'docker compose ps'.")
        return {"ok": False, "peticion": cuerpo,
                "error": f"No se pudo conectar con el agente en {url}. {consejo}"}
    except requests.exceptions.Timeout:
        return {"ok": False, "peticion": cuerpo,
                "error": f"El agente no respondió en {timeout} s. Revisa Executions en n8n."}
    except requests.exceptions.RequestException as exc:
        return {"ok": False, "peticion": cuerpo, "error": f"Error de red: {exc}"}

    try:
        datos = r.json()
    except ValueError:
        datos = r.text

    output = extraer_output(datos)
    resultado = {
        "ok": r.status_code == 200 and output is not None,
        "peticion": cuerpo,
        "status": r.status_code,
        "respuesta_cruda": datos,
        "steps": extraer_steps(datos),
        "output": output,
    }
    if r.status_code != 200:
        resultado["error"] = diagnostico(r.status_code, url)
    elif output is None:
        resultado["error"] = "El servidor respondió 200 pero sin el campo 'output': no cumple el contrato."
    return resultado


# --------------------------------------------------------------------------- #
# Estado de la sesión                                                         #
# --------------------------------------------------------------------------- #
def init_estado():
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"ui-{uuid.uuid4().hex[:8]}"
    st.session_state.setdefault("mensajes", [])          # [{rol, texto, evidencia}]
    st.session_state.setdefault("reserva_confirmada", None)  # dict con datos del comprobante
    st.session_state.setdefault("ultima_evidencia", None)


def nueva_conversacion():
    """Una conversación nueva = sessionId nuevo (reinicia la memoria de n8n)."""
    st.session_state.session_id = f"ui-{uuid.uuid4().hex[:8]}"
    st.session_state.mensajes = []
    st.session_state.reserva_confirmada = None
    st.session_state.ultima_evidencia = None


# --------------------------------------------------------------------------- #
# Interacción con el agente (real o demo)                                     #
# --------------------------------------------------------------------------- #
def conversar(url: str, mensaje: str, confirmado: bool, timeout: int, demo: bool) -> dict:
    if demo:
        return responder_demo(st.session_state.session_id, mensaje, confirmado)
    return enviar_al_agente(url, st.session_state.session_id, mensaje, confirmado, timeout)


def registrar_turno(usuario: str, resultado: dict):
    """Añade el mensaje del usuario y la respuesta del agente al historial."""
    st.session_state.mensajes.append({"rol": "user", "texto": usuario, "evidencia": None})
    if resultado.get("output"):
        texto = resultado["output"]
    else:
        texto = resultado.get("error", "Ocurrió un error inesperado.")
    st.session_state.mensajes.append({"rol": "assistant", "texto": texto, "evidencia": resultado})
    st.session_state.ultima_evidencia = resultado


# --------------------------------------------------------------------------- #
# Interfaz                                                                    #
# --------------------------------------------------------------------------- #
def barra_lateral() -> dict:
    with st.sidebar:
        st.header("⚙️ Configuración")

        demo = st.toggle(
            "Modo demo (sin n8n)",
            value=os.getenv("MODO_DEMO", "0") == "1",
            help="Responde con un backend simulado para probar la interfaz sin el workflow.",
        )

        url = st.text_input(
            "URL del webhook (N8N_CHAT_URL)",
            value=os.getenv("N8N_CHAT_URL", URL_POR_DEFECTO),
            help="Dentro del Codespace: http://n8n:5678/webhook/agente-reservas",
            disabled=demo,
        )
        timeout = st.number_input(
            "Timeout (s)", min_value=5, max_value=300, value=TIMEOUT_POR_DEFECTO, step=5,
            disabled=demo,
        )

        st.divider()
        st.caption(f"Sesión actual: `{st.session_state.session_id}`")
        if st.button("🆕 Nueva conversación", use_container_width=True):
            nueva_conversacion()
            st.rerun()

        st.divider()
        st.caption(
            "Cliente delgado: la confirmación, el panel de evidencia y el PDF se hacen aquí; "
            "n8n razona y persiste. Sin secretos en el repo."
        )
    return {"demo": demo, "url": url.strip(), "timeout": int(timeout)}


def pintar_historial():
    """Chat con historial. Estado vacío en español si no hay mensajes."""
    if not st.session_state.mensajes:
        st.info("👋 Escribe tu solicitud de reserva. Por ejemplo: "
                "*«¿Hay mesa para 4 el viernes a las 20:00?»*")
        return
    for m in st.session_state.mensajes:
        with st.chat_message(m["rol"]):
            st.markdown(m["texto"])


def panel_evidencia():
    """Panel de evidencia del grounding: respuesta cruda + llamadas a herramientas."""
    st.subheader("🔎 Evidencia del grounding")
    ev = st.session_state.ultima_evidencia
    if not ev:
        st.caption("Aquí aparecerá la respuesta cruda del agente tras tu primer mensaje.")
        return

    pet = ev.get("peticion", {})
    st.caption(
        f"status: `{ev.get('status', '—')}`  ·  confirmado: `{pet.get('confirmado')}`  ·  "
        f"sessionId: `{pet.get('sessionId', '—')}`"
    )

    steps = ev.get("steps")
    if steps:
        st.markdown("**Herramientas usadas por el agente**")
        st.json(steps, expanded=False)

    st.markdown("**Respuesta cruda del agente**")
    cruda = ev.get("respuesta_cruda")
    if cruda is None:
        st.caption("No hubo respuesta del servidor (ver el error en el chat).")
    elif isinstance(cruda, (dict, list)):
        st.json(cruda, expanded=False)
    else:
        st.code(str(cruda))


def detectar_intencion_reserva() -> bool:
    """Heurística ligera para mostrar el formulario de confirmación.

    El cliente es delgado: no decide la reserva, solo ofrece confirmar cuando el
    último mensaje del agente sugiere que falta la confirmación explícita.
    """
    for m in reversed(st.session_state.mensajes):
        if m["rol"] == "assistant":
            t = m["texto"].lower()
            return any(p in t for p in ("confirm", "¿reservo", "reservar", "necesito su"))
    return False


def formulario_confirmacion(cfg: dict):
    """Formulario de escritura con confirmación EXPLÍCITA.

    Sin pulsar el botón no se envía nada: el envío con confirmado=true solo ocurre
    dentro del submit de este formulario.
    """
    st.subheader("✅ Confirmar reserva")
    st.caption("La reserva solo se registra en Sheets y Calendar si confirmas aquí (confirmado = true).")

    with st.form("form_confirmacion", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            nombre = st.text_input("Nombre de la reserva")
            personas = st.number_input("Personas", min_value=1, max_value=12, value=2)
        with col2:
            fecha = st.date_input("Fecha")
            turno = st.selectbox("Turno", TURNOS, index=len(TURNOS) - 1)

        acepto = st.checkbox("Confirmo que los datos son correctos y autorizo registrar la reserva.")
        enviar = st.form_submit_button("Confirmar reserva", type="primary",
                                       use_container_width=True)

    if not enviar:
        return

    # Validación en el cliente (cliente delgado).
    errores = []
    if not nombre.strip():
        errores.append("El nombre no puede estar vacío.")
    if turno not in TURNOS:
        errores.append("El turno debe ser uno de los turnos válidos (14:00–20:00).")
    if not acepto:
        errores.append("Debes marcar la casilla de confirmación para registrar la reserva.")
    if errores:
        for e in errores:
            st.warning(e)
        return

    datos = {
        "nombre": nombre.strip(),
        "personas": int(personas),
        "fecha": fecha.isoformat(),
        "turno": turno,
    }
    mensaje = (f"Confirmo la reserva a nombre de {datos['nombre']} para {datos['personas']} "
               f"personas el {datos['fecha']} en el turno de las {datos['turno']}.")

    with st.spinner("Registrando la reserva…"):
        res = conversar(cfg["url"], mensaje, True, cfg["timeout"], cfg["demo"])
    registrar_turno(mensaje, res)

    if res.get("ok"):
        datos["codigo"] = res.get("codigo") or _codigo_desde_texto(res.get("output", ""))
        datos["respuesta"] = res.get("output", "")
        st.session_state.reserva_confirmada = datos
        st.success("Reserva confirmada. Puedes descargar el comprobante abajo.")
    else:
        st.error(res.get("error", "No se pudo registrar la reserva."))
    st.rerun()


def _codigo_desde_texto(texto: str) -> str:
    """Extrae un código RES-XXXX del texto del agente, si aparece."""
    import re

    m = re.search(r"RES-[A-Z0-9]{4,}", texto.upper())
    return m.group(0) if m else "RES-PENDIENTE"


def bloque_comprobante():
    datos = st.session_state.reserva_confirmada
    if not datos:
        return
    st.subheader("🧾 Comprobante")
    st.caption(f"Reserva **{datos.get('codigo', 'RES-?')}** · {datos['nombre']} · "
               f"{datos['personas']} personas · {datos['fecha']} {datos['turno']}")
    pdf_bytes = generar_comprobante_pdf(datos)
    st.download_button(
        "⬇️ Descargar comprobante (PDF)",
        data=pdf_bytes,
        file_name=f"comprobante_{datos.get('codigo', 'reserva')}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )


# --------------------------------------------------------------------------- #
# Main                                                                        #
# --------------------------------------------------------------------------- #
def main():
    st.set_page_config(page_title="Reservas · Grupo04", page_icon="🍽️", layout="wide")
    init_estado()
    cfg = barra_lateral()

    st.title("🍽️ Reservas del restaurante")
    st.caption("Agente conversacional de reservas · Grupo04_Reservas · "
               + ("modo demo" if cfg["demo"] else "conectado a n8n"))

    col_chat, col_lado = st.columns([3, 2], gap="large")

    with col_chat:
        pintar_historial()

        prompt = st.chat_input("Escribe tu mensaje…")
        if prompt:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.spinner("Consultando disponibilidad…"):
                res = conversar(cfg["url"], prompt, False, cfg["timeout"], cfg["demo"])
            registrar_turno(prompt, res)
            st.rerun()

        if detectar_intencion_reserva():
            st.divider()
            formulario_confirmacion(cfg)

        bloque_comprobante()

    with col_lado:
        panel_evidencia()


if __name__ == "__main__":
    main()

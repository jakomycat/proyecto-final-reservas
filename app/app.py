"""Cliente Streamlit del agente de reservas (Grupo04_Reservas).

Cliente delgado: aquí viven la conversación, la confirmación explícita, el panel de
evidencia del grounding y la generación del comprobante en PDF. El razonamiento y la
persistencia (Sheets + Calendar + Gmail) los hace n8n.

Contrato v2 (skills/n8n-webhook-reservas/SKILL.md), implementado en cliente.py:
    1. Conversar: {sessionId, chatInput, confirmado: false} -> {output, propuesta, evidencia}
    2. Confirmar: {sessionId, chatInput, confirmado: true, propuesta} -> {output, reserva}
       (si se rechaza llega solo {output: motivo}, sin reserva)

Ejecutar:
    streamlit run app/app.py
Modo demo sin n8n (para desarrollar la UI):
    MODO_DEMO=1 streamlit run app/app.py   (o activar la casilla en la barra lateral)
"""

from __future__ import annotations

import os
import uuid

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv()  # lee app/.env si existe (ignorado por git)
except ImportError:  # python-dotenv es opcional
    pass

from cliente import URL_POR_DEFECTO, enviar_al_agente
from comprobante import generar_comprobante_pdf
from demo_backend import responder_demo

TIMEOUT_POR_DEFECTO = int(os.getenv("N8N_TIMEOUT_S", "120"))

ETIQUETAS_PROPUESTA = [
    ("nombre", "Nombre"), ("correo", "Correo"), ("personas", "Personas"),
    ("fecha", "Fecha"), ("hora", "Hora"), ("numero_mesa", "Mesa"),
]


# --------------------------------------------------------------------------- #
# Estado de la sesión                                                         #
# --------------------------------------------------------------------------- #
def init_estado():
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"ui-{uuid.uuid4().hex[:8]}"
    st.session_state.setdefault("mensajes", [])               # [{rol, texto}]
    st.session_state.setdefault("propuesta_pendiente", None)  # propuesta del agente por confirmar
    st.session_state.setdefault("reserva_confirmada", None)   # objeto `reserva` devuelto por n8n
    st.session_state.setdefault("ultima_evidencia", None)     # último resultado completo
    st.session_state.setdefault("aviso", None)                # (tipo, texto) a mostrar tras st.rerun()


def nueva_conversacion():
    """Una conversación nueva = sessionId nuevo (reinicia la memoria de n8n)."""
    st.session_state.session_id = f"ui-{uuid.uuid4().hex[:8]}"
    st.session_state.mensajes = []
    st.session_state.propuesta_pendiente = None
    st.session_state.reserva_confirmada = None
    st.session_state.ultima_evidencia = None
    st.session_state.aviso = None


# --------------------------------------------------------------------------- #
# Interacción con el agente (real o demo)                                     #
# --------------------------------------------------------------------------- #
def conversar(cfg: dict, mensaje: str, confirmado: bool, propuesta: dict | None = None) -> dict:
    sid = st.session_state.session_id
    if cfg["demo"]:
        return responder_demo(sid, mensaje, confirmado, propuesta)
    return enviar_al_agente(cfg["url"], sid, mensaje, confirmado, cfg["timeout"], propuesta)


def registrar_turno(usuario: str, resultado: dict):
    """Añade el mensaje del usuario y la respuesta del agente al historial."""
    st.session_state.mensajes.append({"rol": "user", "texto": usuario})
    if resultado.get("ok"):
        texto = resultado["output"]
    else:
        texto = "⚠️ " + resultado.get("error", "Ocurrió un error inesperado.")
    st.session_state.mensajes.append({"rol": "assistant", "texto": texto})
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


def mostrar_aviso():
    """Muestra el aviso pendiente (éxito/error de la última confirmación) una sola vez."""
    aviso = st.session_state.aviso
    if not aviso:
        return
    tipo, texto = aviso
    {"exito": st.success, "error": st.error, "info": st.info}.get(tipo, st.info)(texto)
    st.session_state.aviso = None


def pintar_historial():
    """Chat con historial. Estado vacío en español si no hay mensajes."""
    if not st.session_state.mensajes:
        st.info("👋 Escribe tu solicitud de reserva. Por ejemplo: "
                "*«¿Hay mesa para 4 personas el viernes a las 20:00?»*")
        return
    for m in st.session_state.mensajes:
        with st.chat_message(m["rol"]):
            st.markdown(m["texto"].replace("\n", "  \n"))


def panel_evidencia():
    """Panel de evidencia del grounding: herramientas consultadas + respuesta cruda."""
    st.subheader("🔎 Evidencia del grounding")
    ev = st.session_state.ultima_evidencia
    if not ev:
        st.caption("Aquí aparecerán las consultas del agente y su respuesta cruda tras tu primer mensaje.")
        return

    pet = ev.get("peticion", {})
    st.caption(
        f"status: `{ev.get('status') or '—'}`  ·  confirmado: `{pet.get('confirmado')}`  ·  "
        f"sessionId: `{pet.get('sessionId', '—')}`"
    )

    evidencia = ev.get("evidencia") or []
    if evidencia:
        st.markdown("**Herramientas consultadas por el agente**")
        for paso in evidencia:
            entrada = paso.get("entrada") or {}
            detalle = f" · fecha `{entrada['fecha']}`" if entrada.get("fecha") else ""
            st.markdown(f"- `{paso.get('herramienta', '?')}`{detalle}")
            filas = paso.get("resultado") or []
            if filas:
                st.dataframe(filas, hide_index=True, use_container_width=True)
            else:
                st.caption("Sin filas para esa consulta.")
    elif pet.get("confirmado"):
        st.caption("Confirmación procesada por la rama determinista de n8n (sin herramientas del agente).")
    else:
        st.caption("El agente no consultó herramientas en esta respuesta.")

    with st.expander("Respuesta cruda del agente", expanded=False):
        cruda = ev.get("respuesta_cruda")
        if cruda is None:
            st.caption("No hubo respuesta del servidor (ver el error en el chat).")
        elif isinstance(cruda, (dict, list)):
            st.json(cruda)
        else:
            st.code(str(cruda))


def formulario_confirmacion(cfg: dict):
    """Escritura con confirmación EXPLÍCITA de la propuesta del agente.

    Solo aparece cuando n8n devolvió una `propuesta`. Sus datos no se editan aquí
    (el cliente no inventa la reserva): si algo está mal, se corrige en el chat.
    Sin marcar la casilla y pulsar el botón no se envía nada con confirmado=true.
    """
    p = st.session_state.propuesta_pendiente
    if not p:
        return

    st.subheader("✅ Confirmar reserva")
    st.caption("Revisa la propuesta del agente. Si algo no es correcto, díselo en el chat y te "
               "propondrá otra. La reserva solo se registra si confirmas aquí.")
    st.table({"Dato": [e for _, e in ETIQUETAS_PROPUESTA],
              "Valor": [str(p.get(c, "")) for c, _ in ETIQUETAS_PROPUESTA]})

    with st.form("form_confirmacion", clear_on_submit=False):
        acepto = st.checkbox("Confirmo que los datos son correctos y autorizo registrar la reserva.")
        enviar = st.form_submit_button("Confirmar reserva", type="primary", use_container_width=True)

    if not enviar:
        return
    if not acepto:
        st.warning("Debes marcar la casilla de confirmación para registrar la reserva. No se envió nada.")
        return

    mensaje = (f"Confirmo la reserva a nombre de {p['nombre']} para {p['personas']} personas "
               f"el {p['fecha']} a las {p['hora']} (mesa {p['numero_mesa']}).")
    with st.spinner("Registrando la reserva…"):
        res = conversar(cfg, mensaje, True, p)
    registrar_turno(mensaje, res)

    if res.get("reserva"):
        st.session_state.reserva_confirmada = res["reserva"]
        st.session_state.propuesta_pendiente = None
        st.session_state.aviso = ("exito", "Reserva confirmada. Puedes descargar el comprobante abajo.")
    elif res.get("ok"):
        # n8n respondió, pero rechazó la confirmación (mesa ocupada, datos inválidos, duplicado...).
        st.session_state.propuesta_pendiente = None
        st.session_state.aviso = ("error", f"No se registró la reserva: {res['output']} "
                                           "Pide otra opción al agente en el chat.")
    else:
        # Error de red o del servidor: se conserva la propuesta para reintentar.
        st.session_state.aviso = ("error", res.get("error", "No se pudo registrar la reserva."))
    st.rerun()


def bloque_comprobante():
    r = st.session_state.reserva_confirmada
    if not r:
        return
    st.subheader("🧾 Comprobante")
    st.caption(f"Reserva **{r.get('codigo', 'RES-?')}** · {r.get('nombre', '')} · "
               f"{r.get('personas', '')} personas · {r.get('fecha', '')} {r.get('hora', '')} · "
               f"mesa {r.get('numero_mesa', '')}")
    if r.get("estado_calendar") == "Error":
        st.warning("La reserva quedó registrada, pero no se pudo crear el evento en el calendario.")
    if r.get("estado_correo") == "Error":
        st.warning("La reserva quedó registrada, pero no se pudo enviar el correo de confirmación.")
    st.download_button(
        "⬇️ Descargar comprobante (PDF)",
        data=generar_comprobante_pdf(r),
        file_name=f"comprobante_{r.get('codigo', 'reserva')}.pdf",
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
        mostrar_aviso()
        pintar_historial()

        prompt = st.chat_input("Escribe tu mensaje…")
        if prompt:
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.spinner("Consultando disponibilidad…"):
                res = conversar(cfg, prompt, False)
            registrar_turno(prompt, res)
            if res.get("ok"):
                # La propuesta vigente es siempre la de la última respuesta del agente.
                st.session_state.propuesta_pendiente = res.get("propuesta")
            st.rerun()

        if st.session_state.propuesta_pendiente:
            st.divider()
            formulario_confirmacion(cfg)

        bloque_comprobante()

    with col_lado:
        panel_evidencia()


if __name__ == "__main__":
    main()

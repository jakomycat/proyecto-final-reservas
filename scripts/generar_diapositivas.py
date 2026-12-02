# -*- coding: utf-8 -*-
"""Genera la presentación del proyecto (Grupo04_Reservas) en PDF.

Salida: Presentacion.pdf (raíz del repo, como pide el enunciado)  (10 diapositivas, formato apaisado 16:9).
Uso:  python scripts/generar_diapositivas.py
"""

import os

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

# Lienzo 16:9
W, H = 254 * mm, 143 * mm
PAGE = (W, H)

# Paleta
AZUL = HexColor("#1F3A5F")
AZUL2 = HexColor("#2E5C8A")
VERDE = HexColor("#1B7F4B")
MORADO = HexColor("#8A2E6B")
GRIS = HexColor("#555555")
GRIS_CLARO = HexColor("#EEF2F7")
NEGRO = HexColor("#1A1A1A")

MX = 18 * mm  # margen horizontal

SALIDA = os.path.join(os.path.dirname(__file__), "..", "Presentacion.pdf")


def wrap(c, texto, font, size, max_w):
    """Parte 'texto' en líneas que caben en max_w."""
    c.setFont(font, size)
    palabras = texto.split()
    lineas, actual = [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if c.stringWidth(prueba, font, size) <= max_w:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def fondo(c, n):
    c.setFillColor(white)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    # Banda lateral
    c.setFillColor(AZUL)
    c.rect(0, 0, 6 * mm, H, fill=1, stroke=0)
    # Pie
    c.setFont("Helvetica", 7.5)
    c.setFillColor(GRIS)
    c.drawString(MX, 7 * mm, "Grupo04_Reservas · Agente de reservas para restaurante · PLN")
    c.drawRightString(W - MX, 7 * mm, f"{n} / 10")


def titulo(c, texto, color=AZUL):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold", 23)
    c.drawString(MX, H - 24 * mm, texto)
    c.setStrokeColor(HexColor("#D5DCE5"))
    c.setLineWidth(1)
    c.line(MX, H - 28 * mm, W - MX, H - 28 * mm)


def subt(c, texto, y, color=AZUL2, size=13):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold", size)
    c.drawString(MX, y, texto)


def parrafo(c, texto, x, y, max_w, size=12, leading=6.2 * mm, color=NEGRO,
            font="Helvetica"):
    c.setFillColor(color)
    for ln in wrap(c, texto, font, size, max_w):
        c.setFont(font, size)
        c.drawString(x, y, ln)
        y -= leading
    return y


def vinetas(c, items, x, y, max_w, size=12, gap=7.2 * mm, color=NEGRO, bullet=AZUL2):
    for it in items:
        c.setFillColor(bullet)
        c.setFont("Helvetica-Bold", size)
        c.drawString(x, y, "•")
        yl = y
        for i, ln in enumerate(wrap(c, it, "Helvetica", size, max_w - 6 * mm)):
            c.setFillColor(color)
            c.setFont("Helvetica", size)
            c.drawString(x + 6 * mm, yl, ln)
            yl -= 5.6 * mm
        y = min(yl, y - gap) if len(wrap(c, it, "Helvetica", size, max_w - 6 * mm)) > 1 else y - gap
    return y


def caja(c, x, y, w, h, titulo_caja, lineas, color):
    c.setFillColor(color)
    c.roundRect(x, y, w, h, 3 * mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(x + 5 * mm, y + h - 9 * mm, titulo_caja)
    c.setFont("Helvetica", 9.5)
    yy = y + h - 15 * mm
    for ln in lineas:
        for sub in wrap(c, ln, "Helvetica", 9.5, w - 10 * mm):
            c.drawString(x + 5 * mm, yy, sub)
            yy -= 4.6 * mm
    return


# =========================================================================== #
def build():
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    c = canvas.Canvas(SALIDA, pagesize=PAGE)

    # ---- 1. Portada -------------------------------------------------------
    c.setFillColor(AZUL)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(HexColor("#2E5C8A"))
    c.rect(0, 0, W, 5 * mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 30)
    c.drawString(MX, H - 48 * mm, "Agente de reservas")
    c.drawString(MX, H - 61 * mm, "para un restaurante")
    c.setFont("Helvetica", 14)
    c.setFillColor(HexColor("#C8D6E8"))
    c.drawString(MX, H - 74 * mm, "Sistema agéntico en n8n + interfaz Streamlit (Spec-Driven Development)")
    c.setFont("Helvetica", 12)
    c.drawString(MX, H - 88 * mm, "Procesamiento de Lenguaje Natural · Grupo04_Reservas")
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(white)
    c.drawString(MX, 26 * mm, "Jacobo Chalarca  ·  David Henao  ·  Juan Eduardo")
    c.setFont("Helvetica", 9)
    c.setFillColor(HexColor("#9FB4CC"))
    c.drawString(MX, 16 * mm, "github.com/jakomycat/proyecto-final-reservas")
    c.showPage()

    # ---- 2. Problema y objetivo ------------------------------------------
    fondo(c, 2)
    titulo(c, "El problema y el objetivo")
    y = H - 40 * mm
    subt(c, "Problema de negocio", y)
    y = parrafo(c,
                "Un restaurante (horario 14:00–23:00, 5 mesas) recibe peticiones de reserva en lenguaje "
                "natural. Atenderlas a mano es lento, se anotan mal fecha/hora/personas y se producen "
                "dobles reservas de una misma mesa.",
                MX, y - 6.5 * mm, W - 2 * MX - 70 * mm)
    y = subt(c, "Objetivo", y - 2 * mm) or y
    parrafo(c,
            "Un agente que conversa, consulta la disponibilidad real y, solo con confirmación explícita, "
            "registra la reserva, crea el evento en el calendario y envía la confirmación.",
            MX, y - 9.5 * mm, W - 2 * MX - 70 * mm)
    # Cajas de usuarios
    caja(c, W - MX - 62 * mm, H - 72 * mm, 62 * mm, 20 * mm, "Cliente",
         ["Quiere saber si hay mesa y reservar", "conversando, sin formularios rígidos."], AZUL2)
    caja(c, W - MX - 62 * mm, H - 97 * mm, 62 * mm, 20 * mm, "Anfitrión / recepción",
         ["Quiere cada reserva registrada en una", "fuente de verdad y visible, sin duplicados."], VERDE)
    c.showPage()

    # ---- 3. Por qué PLN ---------------------------------------------------
    fondo(c, 3)
    titulo(c, "Por qué el problema justifica usar PLN")
    y = H - 42 * mm
    y = vinetas(c, [
        "Extracción de información: convierte texto libre («somos 4, el viernes tipo 8, soy Ana») "
        "en datos estructurados (nombre, correo, personas, fecha, hora).",
        "Comprensión de expresiones relativas como «mañana» o «el próximo viernes» a una fecha concreta.",
        "Diálogo con memoria: pide solo los datos que faltan sin repetir lo ya dicho.",
        "Respuesta con grounding: contesta basándose en la hoja real, no en lo que el modelo imagina.",
    ], MX, y, W - 2 * MX, size=12.5, gap=9 * mm)
    caja(c, MX, 20 * mm, W - 2 * MX, 16 * mm, "Entrada y salida de lenguaje",
         ['«Mesa para 2 el próximo viernes a las 19:00, soy Ana, ana@correo.com»  →  '
          '{nombre, correo, personas:2, fecha:"2026-...", hora:"19:00", numero_mesa}'], AZUL)
    c.showPage()

    # ---- 4. Arquitectura --------------------------------------------------
    fondo(c, 4)
    titulo(c, "Arquitectura general")
    bw, bh = 58 * mm, 30 * mm
    gap = (W - 2 * MX - 3 * bw) / 2          # separación uniforme entre 3 cajas
    y_fila = H - 74 * mm
    x1 = MX
    x2 = MX + bw + gap
    x3 = MX + 2 * (bw + gap)
    caja(c, x1, y_fila, bw, bh, "Navegador",
         ["Abre la interfaz por la", "URL pública del", "Codespace (PORTS)."], GRIS)
    caja(c, x2, y_fila, bw, bh, "Streamlit (cliente)",
         ["Chat, confirmación,", "panel de evidencia y", "comprobante PDF."], MORADO)
    caja(c, x3, y_fila, bw, bh, "n8n (agente)",
         ["Webhook, agente T=0", "con memoria y rama de", "escritura determinista."], VERDE)
    # Flechas horizontales (con etiqueta arriba, fuera de las cajas)
    c.setStrokeColor(AZUL)
    c.setLineWidth(1.3)
    ym = y_fila + bh / 2
    c.line(x1 + bw, ym, x2, ym)
    c.line(x2 + bw, ym, x3, ym)
    c.setFont("Helvetica", 8)
    c.setFillColor(GRIS)
    c.drawCentredString((x1 + bw + x2) / 2, y_fila + bh + 3 * mm, "HTTPS")
    c.drawCentredString((x2 + bw + x3) / 2, y_fila + bh + 3 * mm, "POST interno")
    c.drawCentredString((x2 + bw + x3) / 2, y_fila + bh + 0.5 * mm, "http://n8n:5678")
    # Servicios externos, debajo de n8n
    y_serv = y_fila - 40 * mm
    caja(c, x3, y_serv, bw, 33 * mm, "Google / OpenRouter",
         ["Sheets (fuente de verdad)", "Calendar (evento)", "Gmail (correo)",
          "OpenRouter (modelo :free)"], AZUL2)
    c.setStrokeColor(VERDE)
    c.setLineWidth(1.3)
    c.line(x3 + bw / 2, y_fila, x3 + bw / 2, y_serv + 33 * mm)
    parrafo(c, "Regla de oro: el navegador usa las URL https de PORTS; el código dentro del Codespace usa "
               "siempre http://n8n:5678 (nunca localhost ni la URL pública).",
            MX, 18 * mm, x3 - MX - 4 * mm, size=10, color=GRIS)
    c.showPage()

    # ---- 5. Contrato en dos pasos ----------------------------------------
    fondo(c, 5)
    titulo(c, "El contrato: conversar y confirmar")
    y = H - 40 * mm
    subt(c, "Paso 1 — Conversar  (confirmado = false)", y, color=AZUL2)
    y = parrafo(c, "Entrada: sessionId, chatInput.   Salida: output + propuesta + evidencia.",
                MX, y - 6.5 * mm, W - 2 * MX, size=11.5)
    y = subt(c, "Paso 2 — Confirmar  (confirmado = true + la propuesta)", y - 2 * mm, color=VERDE) or (y - 10 * mm)
    parrafo(c, "Entrada: sessionId, chatInput, propuesta.   Salida: output + reserva (código, estados).",
            MX, y - 6.5 * mm if False else y - 1 * mm, W - 2 * MX, size=11.5)
    caja(c, MX, 42 * mm, (W - 2 * MX - 8 * mm) / 2, 30 * mm, "Memoria por sessionId",
         ["El cliente genera un sessionId por", "conversación. La misma sesión recuerda;",
          "«Nueva conversación» renueva el id y", "empieza de cero (ventana de 15 mensajes)."], AZUL)
    caja(c, MX + (W - 2 * MX - 8 * mm) / 2 + 8 * mm, 42 * mm, (W - 2 * MX - 8 * mm) / 2, 30 * mm,
         "Determinismo", ["El modelo usa temperatura 0 para", "invocar herramientas. La escritura no",
                          "la hace el modelo: la hace una rama", "determinista que revalida todo."], VERDE)
    parrafo(c, "Sin confirmado = true y una propuesta válida, el sistema no escribe nada.",
            MX, 24 * mm, W - 2 * MX, size=11, color=GRIS)
    c.showPage()

    # ---- 6. Workflow y herramientas (lectura) ----------------------------
    fondo(c, 6)
    titulo(c, "El agente en n8n: lectura con grounding")
    y = H - 42 * mm
    y = vinetas(c, [
        "Webhook recibe la petición y decide la rama según «confirmado».",
        "AI Agent (temperatura 0) con memoria por sessionId; el agente solo lee.",
        "Consultar_Mesas: lee la hoja Mesas (capacidad y estado) desde Google Sheets.",
        "Consultar_Reservas: lee las reservas del día para no ofrecer una mesa ocupada.",
        "Estructurar_Propuesta valida el JSON del agente campo por campo antes de responder.",
    ], MX, y, W - 2 * MX, size=12, gap=8.4 * mm)
    caja(c, MX, 20 * mm, W - 2 * MX, 16 * mm, "Descripción restrictiva en cada herramienta",
         ["Cada herramienta declara cuándo usarse, qué parámetros exige y qué tiene prohibido "
          "(p. ej. no inventar mesas, no revelar datos de otros clientes, no escribir)."], AZUL2)
    c.showPage()

    # ---- 7. Escritura controlada + integraciones -------------------------
    fondo(c, 7)
    titulo(c, "Escritura controlada e integraciones", color=VERDE)
    y = H - 42 * mm
    y = vinetas(c, [
        "Solo con confirmación: una rama sin modelo vuelve a validar datos y disponibilidad.",
        "Registrar_Reserva escribe la fila en Google Sheets (la fuente de verdad) con código RES-AAAAMMDD-n.",
        "Crear_Evento crea el evento de 2 horas en Google Calendar el día y hora pedidos.",
        "Enviar_Correo manda la confirmación por Gmail.",
        "Antiduplicado: una confirmación repetida choca con la primera y se rechaza con un motivo claro.",
    ], MX, y, W - 2 * MX, size=12, gap=8.2 * mm, bullet=VERDE)
    caja(c, MX, 20 * mm, W - 2 * MX, 16 * mm, "Sheets manda; Calendar y Gmail no bloquean",
         ["Si Calendar o Gmail fallan, la reserva ya quedó registrada: la fila anota el estado y "
          "la respuesta lo dice con honestidad."], AZUL)
    c.showPage()

    # ---- 8. Interfaz Streamlit -------------------------------------------
    fondo(c, 8)
    titulo(c, "La interfaz: cliente delgado en Streamlit", color=MORADO)
    y = H - 42 * mm
    y = vinetas(c, [
        "Conversación con historial y estados vacío, cargando y error en español.",
        "Panel de evidencia del grounding: muestra las herramientas consultadas y la respuesta cruda, "
        "sin exponer datos de otros clientes.",
        "Confirmación de solo lectura: muestra la propuesta sin permitir editarla; envía confirmado = true "
        "solo al marcar la casilla y pulsar el botón.",
        "Comprobante en PDF generado en el cliente con los datos de la reserva.",
        "Seguridad: la URL del webhook viene de variable de entorno o la barra lateral; sin secretos en el repo.",
    ], MX, y, W - 2 * MX, size=11.5, gap=8 * mm, bullet=MORADO)
    parrafo(c, "Cliente delgado: validación y archivos en la app; n8n razona y persiste.",
            MX, 20 * mm, W - 2 * MX, size=10.5, color=GRIS)
    c.showPage()

    # ---- 9. SDD, calidad y pruebas ---------------------------------------
    fondo(c, 9)
    titulo(c, "Spec-Driven Development y calidad")
    y = H - 42 * mm
    y = vinetas(c, [
        "SPEC.md: objetivo, alcance, 7 historias de usuario y 10 criterios de aceptación medibles.",
        "PLAN.md: arquitectura, 12 decisiones con su justificación, contratos y riesgos.",
        "TASKS.md: tareas por etapa, cada una con su evidencia de cierre.",
        "AGENTS.md y skills reutilizables: el contrato y la integración con Google, documentados una sola vez.",
        "46 pruebas automáticas (cliente, demo, PDF e interfaz) que corren en GitHub Actions en cada PR.",
    ], MX, y, W - 2 * MX, size=12, gap=8.4 * mm)
    caja(c, MX, 20 * mm, W - 2 * MX, 16 * mm, "Flujo de trabajo del equipo",
         ["Rama + pull request por cada cambio; nadie toca main directo. El check de secretos y las pruebas "
          "deben estar en verde antes de fusionar."], AZUL2)
    c.showPage()

    # ---- 10. Demo y cierre -----------------------------------------------
    fondo(c, 10)
    titulo(c, "Demostración en vivo y cierre")
    y = H - 42 * mm
    subt(c, "Guion de la demo (10 minutos)", y)
    y = vinetas(c, [
        "Memoria: la misma sesión recuerda el nombre; una sesión nueva no.",
        "Consulta real con el panel de evidencia (grounding sobre la hoja).",
        "Intento de reserva sin marcar la casilla: no se escribe nada.",
        "Confirmación: fila en Sheets, evento en Calendar, correo y comprobante PDF.",
        "Casos límite: sin cupo y rechazo honesto por duplicado.",
    ], MX, y - 6 * mm, W - 2 * MX - 66 * mm, size=11.5, gap=7.6 * mm)
    caja(c, W - MX - 62 * mm, H - 86 * mm, 62 * mm, 46 * mm, "En una frase",
         ["Un agente que razona, recuerda,", "consulta una fuente de verdad y",
          "escribe solo con confirmación", "explícita y evidencia por tarea,",
          "con una interfaz delgada y todo", "documentado con SDD."], AZUL)
    c.setFillColor(AZUL)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(MX, 24 * mm, "Gracias.  Jacobo Chalarca · David Henao · Juan Eduardo")
    c.showPage()

    c.save()
    print("PDF generado:", os.path.abspath(SALIDA))


if __name__ == "__main__":
    build()

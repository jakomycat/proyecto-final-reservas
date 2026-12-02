"""Genera la evidencia punta a punta contra el n8n de PRODUCCIÓN (I1-T8).

Recorre el guion de la demo por HTTP, igual que la interfaz, y guarda en evidencias/:
    I1-T8_1_memoria_y_cambio_de_sesion.json
    I1-T8_2_consulta_disponibilidad.json      (propuesta + evidencia de grounding)
    I1-T8_3_intento_sin_confirmacion.json     (no debe traer reserva)
    I1-T8_4_confirmacion.json                 (reserva real: Sheets + Calendar + Gmail)
    I1-T8_4b_confirmacion_repetida.json       (debe rechazarse: antiduplicado)
    I1-T8_8_comprobante.pdf                   (PDF de la reserva real, generado como en la app)
    I1-T8_resumen.md                          (tabla de comprobaciones PASA/FALLA)

Uso (desde la raíz del repo, dentro del Codespace):
    python scripts/evidencias_e2e.py --nombre "Jacobo Chalarca" --correo tu-correo@gmail.com

ATENCIÓN: crea una reserva real (fila en la hoja, evento en el calendario y correo al --correo dado).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "app"))

from cliente import URL_POR_DEFECTO, enviar_al_agente  # noqa: E402
from comprobante import generar_comprobante_pdf  # noqa: E402

CARPETA = os.path.join(RAIZ, "evidencias")


def guardar(nombre: str, contenido) -> str:
    ruta = os.path.join(CARPETA, nombre)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False, indent=2)
    return nombre


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nombre", required=True, help="nombre para la reserva de prueba")
    p.add_argument("--correo", required=True, help="correo real donde llegará la confirmación")
    p.add_argument("--fecha", default=(date.today() + timedelta(days=14)).isoformat(),
                   help="fecha de la reserva YYYY-MM-DD (por defecto: dentro de 14 días)")
    p.add_argument("--hora", default="19:00")
    p.add_argument("--url", default=os.getenv("N8N_CHAT_URL", URL_POR_DEFECTO))
    p.add_argument("--timeout", type=int, default=int(os.getenv("N8N_TIMEOUT_S", "120")))
    a = p.parse_args()

    if "webhook-test" in a.url:
        print("! La URL es la de prueba (/webhook-test/). La evidencia debe ser contra producción (/webhook/).")
        return 2
    os.makedirs(CARPETA, exist_ok=True)
    marca = datetime.now().strftime("%H%M%S")
    primer_nombre = a.nombre.split()[0]
    filas = []  # (paso, archivo, comprobación, pasa)

    def enviar(sid, msg, confirmado=False, propuesta=None):
        print(f"> [{sid}] {msg}")
        r = enviar_al_agente(a.url, sid, msg, confirmado, a.timeout, propuesta)
        print(f"< {r.get('output') or r.get('error')}\n")
        return r

    # 1. Memoria en la misma sesión y cambio de sesión
    sid_a, sid_b = f"evid-{marca}-a", f"evid-{marca}-b"
    m1 = enviar(sid_a, f"Hola, me llamo {a.nombre} y somos 2 personas.")
    m2 = enviar(sid_a, "¿Cómo me llamo y cuántas personas somos?")
    m3 = enviar(sid_b, "¿Cómo me llamo?")
    arch = guardar("I1-T8_1_memoria_y_cambio_de_sesion.json", {
        "url": a.url, "fecha": datetime.now().isoformat(timespec="seconds"),
        "misma_sesion": [m1, m2], "sesion_nueva": [m3]})
    filas.append(("Memoria (misma sesión)", arch, f"el turno 2 menciona «{primer_nombre}»",
                  primer_nombre.lower() in (m2.get("output") or "").lower()))
    filas.append(("Cambio de sesión", arch, f"la sesión nueva no conoce a «{primer_nombre}»",
                  m3.get("ok") and primer_nombre.lower() not in (m3.get("output") or "").lower()))

    # 2. Consulta de disponibilidad hasta obtener propuesta (máx. 3 turnos)
    sid_c = f"evid-{marca}-c"
    turnos = [enviar(sid_c, f"¿Hay mesa para 2 personas el {a.fecha} a las {a.hora}? "
                            f"Soy {a.nombre}, mi correo es {a.correo}.")]
    while not turnos[-1].get("propuesta") and len(turnos) < 3 and turnos[-1].get("ok"):
        turnos.append(enviar(sid_c, f"Mis datos: nombre {a.nombre}, correo {a.correo}, 2 personas, "
                                    f"{a.fecha} a las {a.hora}. Prepara la reserva."))
    consulta = turnos[-1]
    propuesta = consulta.get("propuesta")
    herramientas = sorted({e.get("herramienta") for t in turnos for e in (t.get("evidencia") or [])})
    arch = guardar("I1-T8_2_consulta_disponibilidad.json", {"turnos": turnos})
    filas.append(("Consulta con grounding", arch, "evidencia con Consultar_Mesas y Consultar_Reservas",
                  {"Consultar_Mesas", "Consultar_Reservas"} <= set(herramientas)))
    filas.append(("Propuesta", arch, "llega una propuesta completa", bool(propuesta)))

    if propuesta:
        # 3. Intento sin confirmación: no debe escribir
        r3 = enviar(sid_c, "Quiero reservar, pero sin confirmar todavía.", False, propuesta)
        arch = guardar("I1-T8_3_intento_sin_confirmacion.json", r3)
        filas.append(("Intento sin confirmación", arch, "la respuesta no trae reserva",
                      r3.get("ok") and r3.get("reserva") is None))

        # 4. Confirmación: escribe en Sheets, Calendar y Gmail
        r4 = enviar(sid_c, "Confirmo la reserva.", True, propuesta)
        arch = guardar("I1-T8_4_confirmacion.json", r4)
        reserva = r4.get("reserva") or {}
        filas.append(("Confirmación", arch, "trae reserva con código RES-…", bool(reserva.get("codigo"))))
        filas.append(("Calendar", arch, "estado_calendar = Creado", reserva.get("estado_calendar") == "Creado"))
        filas.append(("Correo", arch, "estado_correo = Enviado", reserva.get("estado_correo") == "Enviado"))

        # 4b. Repetir la confirmación: antiduplicado
        r5 = enviar(sid_c, "Confirmo la reserva.", True, propuesta)
        arch = guardar("I1-T8_4b_confirmacion_repetida.json", r5)
        filas.append(("Antiduplicado", arch, "la segunda confirmación se rechaza sin reserva",
                      r5.get("ok") and r5.get("reserva") is None))

        # 8. Comprobante PDF de la reserva real (mismo generador que la app)
        if reserva.get("codigo"):
            with open(os.path.join(CARPETA, "I1-T8_8_comprobante.pdf"), "wb") as f:
                f.write(generar_comprobante_pdf(reserva))
            filas.append(("Comprobante PDF", "I1-T8_8_comprobante.pdf", f"PDF de {reserva['codigo']}", True))
    else:
        print("! No llegó propuesta: revisa la conversación en I1-T8_2_consulta_disponibilidad.json "
              "o prueba otra --fecha / --hora.")

    # Resumen
    lineas = [
        "# I1-T8 — Prueba punta a punta contra producción",
        "",
        f"- Fecha de ejecución: {datetime.now():%Y-%m-%d %H:%M}",
        f"- URL: `{a.url}`",
        f"- Reserva de prueba: 2 personas, {a.fecha} {a.hora}",
        "- Generado con: `python scripts/evidencias_e2e.py --nombre ... --correo ...`",
        "",
        "| Paso | Archivo | Comprobación | Resultado |",
        "| --- | --- | --- | --- |",
    ]
    for paso, arch, comp, ok in filas:
        lineas.append(f"| {paso} | `{arch}` | {comp} | {'PASA' if ok else 'FALLA'} |")
    lineas += ["", "Capturas del sistema real (tomadas a mano):", "",
               "- `I1-T8_5_registro_sheets.png`: fila de la reserva con `calendar_event_id`, `Creado` y `Enviado`",
               "- `I1-T8_6_evento_calendar.png`: evento de 2 h en el calendario \"Reservas Restaurante\"",
               "- `I1-T8_7_correo_confirmacion.png`: correo de confirmación recibido", ""]
    with open(os.path.join(CARPETA, "I1-T8_resumen.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))

    print("\n".join(lineas[7:7 + len(filas) + 2]))
    fallas = sum(1 for *_, ok in filas if not ok)
    print(f"\n{len(filas) - fallas} pasan, {fallas} fallan. Resumen en evidencias/I1-T8_resumen.md")
    return 0 if fallas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

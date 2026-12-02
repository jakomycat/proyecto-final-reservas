#!/usr/bin/env bash
# Genera toda la evidencia automatizable de TASKS.md en evidencias/ (dentro del Codespace).
#
# Uso, desde la raíz del repo, con n8n de producción publicado:
#   bash scripts/generar_evidencias.sh "Tu Nombre" tu-correo@gmail.com
#
# Después solo faltan 3 capturas manuales (Sheets, Calendar y correo): ver evidencias/README.md.
set -uo pipefail

if [ $# -lt 2 ]; then
  echo "Uso: bash scripts/generar_evidencias.sh \"Nombre Apellido\" correo@ejemplo.com"
  exit 2
fi
NOMBRE="$1"
CORREO="$2"

cd "$(git rev-parse --show-toplevel)" || exit 1
mkdir -p evidencias
E=evidencias

echo "== I1-T1 estructura del repo"
{ echo "# git ls-tree (archivos versionados), $(date '+%Y-%m-%d %H:%M')"; git ls-tree -r --name-only HEAD; } \
  > "$E/I1-T1_estructura.txt"

echo "== I1-T2 contenedores"
docker compose -f .devcontainer/docker-compose.yml ps > "$E/I1-T2_compose_ps.txt" 2>&1

echo "== I1-T3 verificación del entorno"
bash scripts/verificar_entorno.sh > "$E/I1-T3_verificar_entorno.txt" 2>&1

echo "== I1-T4 secretos"
bash scripts/revisar_secretos.sh > "$E/I1-T4_revisar_secretos.txt" 2>&1

echo "== I1-T5 variable del calendario (enmascarada)"
CAL=$(docker compose -f .devcontainer/docker-compose.yml exec -T n8n printenv RESERVAS_CALENDAR_ID 2>/dev/null | tr -d '\r')
if [ -n "$CAL" ]; then
  echo "RESERVAS_CALENDAR_ID definido en el contenedor n8n: ${CAL:0:6}…@${CAL#*@}" > "$E/I1-T5_calendar_id.txt"
else
  echo "RESERVAS_CALENDAR_ID NO definido en el contenedor n8n" > "$E/I1-T5_calendar_id.txt"
fi
cat "$E/I1-T5_calendar_id.txt"

echo "== I1-T7 pruebas automáticas"
python -m pytest -v > "$E/I1-T7_pytest.txt" 2>&1
tail -1 "$E/I1-T7_pytest.txt"

echo "== I1-T8 prueba punta a punta contra producción (crea una reserva real)"
python scripts/evidencias_e2e.py --nombre "$NOMBRE" --correo "$CORREO"
E2E=$?

echo
echo "Listo. Archivos en $E/:"
ls -1 "$E"
echo
echo "Faltan 3 capturas manuales (ver evidencias/README.md):"
echo "  $E/I1-T8_5_registro_sheets.png  $E/I1-T8_6_evento_calendar.png  $E/I1-T8_7_correo_confirmacion.png"
exit $E2E

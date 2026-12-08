#!/bin/sh
# Importa una sola vez los flujos de monitoreo y reportes (n8n/flujos/).
# Uso, desde la raíz del proyecto y con n8n encendido:
#   docker compose exec n8n sh /n8n/importar-flujos.sh
# Volver a ejecutarlo reemplaza lo configurado en esos flujos desde el editor.
set -e
: "${TELEGRAM_CHAT_ID:?Define TELEGRAM_CHAT_ID en .env y recrea el servicio n8n}"

copia=$(mktemp -d)
for flujo in /n8n/flujos/*.json; do
  sed "s/TU_CHAT_ID/$TELEGRAM_CHAT_ID/g" "$flujo" > "$copia/$(basename "$flujo")"
done
n8n import:workflow --separate --input="$copia"
rm -rf "$copia"

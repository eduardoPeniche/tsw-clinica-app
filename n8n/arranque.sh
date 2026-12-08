#!/bin/sh
# Prepara n8n antes de iniciarlo: registra la credencial de Telegram e importa y
# publica el flujo versionado. Se ejecuta en cada arranque, así que el flujo del
# repositorio reemplaza los cambios hechos en el editor que no se exportaron.
set -e

credenciales=/tmp/credenciales.json
printf '[{"id":"TelegramClinica1","name":"Telegram Clínica","type":"telegramApi","data":{"accessToken":"%s"}}]' \
  "$TELEGRAM_BOT_TOKEN" > "$credenciales"
n8n import:credentials --input="$credenciales"
rm -f "$credenciales"

# El chat ID no se versiona: se escribe en una copia temporal del flujo.
flujo=/tmp/clinica-eventos.json
sed "s/TU_CHAT_ID/$TELEGRAM_CHAT_ID/g" /n8n/workflows/clinica-eventos.json > "$flujo"
n8n import:workflow --input="$flujo"
rm -f "$flujo"
n8n publish:workflow --id=ClinicaEventos01

exec n8n start

#!/usr/bin/env sh
# Buat sertifikat TLS self-signed untuk deploy on-premise/LAN.
# Pemakaian:  sh deploy/gen-selfsigned-cert.sh <hostname> [ip]
#   contoh:   sh deploy/gen-selfsigned-cert.sh erp.local 192.168.1.10
#
# Untuk produksi publik, pakai sertifikat dari CA tepercaya / Let's Encrypt,
# lalu taruh fullchain.pem + privkey.pem di deploy/certs/.
set -e

HOST="${1:-erp.local}"
IP="${2:-127.0.0.1}"
DIR="$(dirname "$0")/certs"
mkdir -p "$DIR"

openssl req -x509 -nodes -newkey rsa:2048 -days 825 \
  -keyout "$DIR/privkey.pem" \
  -out "$DIR/fullchain.pem" \
  -subj "/CN=$HOST" \
  -addext "subjectAltName=DNS:$HOST,IP:$IP"

echo "Sertifikat self-signed dibuat di $DIR/ (privkey.pem, fullchain.pem) untuk CN=$HOST, IP=$IP."
echo "Jalankan: docker compose -f docker-compose.yml -f docker-compose.https.yml up -d --build"

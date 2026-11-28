#!/usr/bin/env bash
# A9 · paso 5: simulación de los hermanos DE 1 EN 1, con log y memoria libre antes de cada una.
# Uso (Git Bash, desde reto4/):  PY=<python> bash src/slc/a9_cola.sh "<nombre> <semilla>" ...
set -u
MIN_MB=${MIN_MB:-2500}
ESPERA_MAX=${ESPERA_MAX:-600}
PY=${PY:-.venv/Scripts/python.exe}
LOGS=resultados/slc/a9/logs
mkdir -p "$LOGS"
COLA="$LOGS/cola.log"
libre_mb() { awk '/MemFree/ {print int($2/1024)}' /proc/meminfo; }
for trabajo in "$@"; do
  read -r nombre semilla <<<"$trabajo"
  tag="sim_${nombre}_semilla${semilla}"
  esperado=0
  while [ "$(libre_mb)" -lt "$MIN_MB" ]; do
    if [ "$esperado" -ge "$ESPERA_MAX" ]; then
      echo "$(date '+%F %T') PARADA: memoria libre $(libre_mb) MB < $MIN_MB MB; no se lanza $tag" | tee -a "$COLA"; exit 3
    fi
    sleep 30; esperado=$((esperado + 30))
  done
  echo "$(date '+%F %T') INICIO $tag (memoria libre $(libre_mb) MB)" | tee -a "$COLA"
  "$PY" src/slc/simular_hermanos.py "$nombre" 4096 "$semilla" > "$LOGS/$tag.log" 2>&1
  codigo=$?
  echo "$(date '+%F %T') FIN $tag código $codigo (memoria libre $(libre_mb) MB)" | tee -a "$COLA"
  [ "$codigo" -ne 0 ] && { echo "$(date '+%F %T') PARADA: $tag falló" | tee -a "$COLA"; exit "$codigo"; }
done
echo "$(date '+%F %T') COLA TERMINADA" | tee -a "$COLA"

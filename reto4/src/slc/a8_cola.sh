#!/usr/bin/env bash
# A8 · cola de ejecuciones DE 1 EN 1 (orden del integrador), con log y memoria libre antes de cada una.
# Uso (Git Bash, desde reto4/):  bash src/slc/a8_cola.sh "<t> <s> <elemento> <semilla>" ...
# Log general: resultados/slc/a8/logs/cola.log; uno por proceso: resultados/slc/a8/logs/<nombre>.log
# Si la memoria libre no llega a MIN_MB tras esperar ESPERA_MAX s, la cola se para (hay que preguntar).
set -u
MIN_MB=${MIN_MB:-2500}
ESPERA_MAX=${ESPERA_MAX:-600}
# PY: el Python del entorno. Por defecto el .venv; se puede cambiar (p. ej. si la ruta del .venv es tan
# larga que Windows no carga las DLL: «El nombre del archivo o la extensión es demasiado largo»).
PY=${PY:-.venv/Scripts/python.exe}
LOGS=resultados/slc/a8/logs
mkdir -p "$LOGS"
COLA="$LOGS/cola.log"

libre_mb() { awk '/MemFree/ {print int($2/1024)}' /proc/meminfo; }

for trabajo in "$@"; do
  read -r t s elemento semilla <<<"$trabajo"
  nombre="a8_${elemento}_t${t}_s${s}_semilla${semilla}"
  esperado=0
  while [ "$(libre_mb)" -lt "$MIN_MB" ]; do
    if [ "$esperado" -ge "$ESPERA_MAX" ]; then
      echo "$(date '+%F %T') PARADA: memoria libre $(libre_mb) MB < $MIN_MB MB tras ${ESPERA_MAX} s; no se lanza $nombre" | tee -a "$COLA"
      exit 3
    fi
    sleep 30; esperado=$((esperado + 30))
  done
  echo "$(date '+%F %T') INICIO $nombre (memoria libre $(libre_mb) MB)" | tee -a "$COLA"
  "$PY" src/slc/comprobacion_a8.py ejecutar "$t" "$s" "$elemento" 4096 "$semilla" > "$LOGS/$nombre.log" 2>&1
  codigo=$?
  echo "$(date '+%F %T') FIN $nombre código $codigo (memoria libre $(libre_mb) MB)" | tee -a "$COLA"
  if [ "$codigo" -ne 0 ]; then
    echo "$(date '+%F %T') PARADA: $nombre falló (ver $LOGS/$nombre.log)" | tee -a "$COLA"
    exit "$codigo"
  fi
done
echo "$(date '+%F %T') COLA TERMINADA" | tee -a "$COLA"

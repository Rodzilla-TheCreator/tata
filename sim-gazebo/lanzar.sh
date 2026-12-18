#!/usr/bin/env bash
# TaTa · lanzar.sh — genera el mundo (si falta) y abre Gazebo 3D + la consola. Correrlo DESDE EL ESCRITORIO de la
# máquina (no por ssh), o con DISPLAY=:0 si la sesión gráfica está abierta.
#   ./sim-gazebo/lanzar.sh                 # normal
#   ./sim-gazebo/lanzar.sh ogre            # si la gráfica es vieja o en WSL2 se ve mal
#   ./sim-gazebo/lanzar.sh --liviano       # sin procesar imágenes: el ArUco sale de la geometría (con el ruido medido)
#   ./sim-gazebo/lanzar.sh --carril        # las cintas de carril de G (06-dic) en vez de la franja de RETHINK
#   ./sim-gazebo/lanzar.sh --linea         # el LINE FOLLOWER andando (campo_linea.py): sigue la franja de RETHINK, cuenta
#                                          # los protectores, para en la bahía y gira (la aceptación del taller, J)
#   ./sim-gazebo/lanzar.sh --linea taller  # lo mismo en el sitio taller (cinta amarilla y cajas naranja)
#   ./sim-gazebo/lanzar.sh --linea --semilla 3 --bahia 2 --mal   # otra corrida, otra bahía, el equipo mal calibrado
# (18-dic) El piso lleva el line follower vigente: la franja amarilla al pie de cada cara y un protector naranja en
# cada poste (encargos H y J). El mundo se regenera cada vez.
cd "$(dirname "$0")"
MOTOR=ogre2; EXTRA=(); LINEAS=franja; LINEA=""; SITIO=rethink; LEXTRA=()
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  a="${args[$i]}"
  case "$a" in
    ogre|ogre2) MOTOR="$a";;
    --liviano) EXTRA+=(--aruco-geometrico);;
    --carril) LINEAS=carril;;
    --linea) LINEA=1;;
    rethink|taller) SITIO="$a";;
    --mal) LEXTRA+=(--mal);;
    --semilla|--bahia) LEXTRA+=("$a" "${args[$((i + 1))]}"); i=$((i + 1));;
  esac
done
# el Python que tiene los bindings de Gazebo (los de apt van al Python del sistema; un venv activo no los ve)
PY=""
for p in /usr/bin/python3 python3 python3.12 python3.10; do
  if command -v "$p" > /dev/null && "$p" -c "import gz.transport13" 2> /dev/null; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then echo "Ningún python3 encuentra gz.transport13: correr primero ./sim-gazebo/instalar.sh"; exit 1; fi
# superspeed es una laptop híbrida (Iris Xe + RTX 4070): que Gazebo dibuje con la NVIDIA, no con la Intel
if command -v nvidia-smi > /dev/null && nvidia-smi > /dev/null 2>&1; then
  export __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia
fi
if [ -n "$LINEA" ]; then
  # el mundo de la franja (franja_mundo.py) lo genera y lo abre campo_linea.py, en su partición (no se cruza con otro
  # Gazebo abierto). Avanza ~4 veces más lento que el tiempo real: espera cada cuadro de las cámaras
  exec "$PY" campo_linea.py --sim --gz --ventana --sitio "$SITIO" "${LEXTRA[@]}"
fi
"$PY" generar_mundo.py --motor "$MOTOR" --lineas "$LINEAS"
exec "$PY" correr.py "${EXTRA[@]}"

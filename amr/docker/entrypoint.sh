#!/bin/bash
# =============================================================================
# Entrypoint fuer den ROS-2-Container (ROS 2 Jazzy)
# Die Distribution kommt aus ROS_DISTRO (im Dockerfile gesetzt).
# Sourced ROS2, optionale Workspaces und fuehrt den uebergebenen Befehl aus.
# =============================================================================

set -e

# Als PID 1 (docker run, compose up) zuerst den Waechter starten: Er beendet den Stack bei docker stop
# wie mit Strg+C und ruft dieses Skript als Kind erneut auf. Vor dem Laden der Umgebung, denn bis
# dahin ginge ein SIGTERM verloren. Es bleibt nur der Start von Python selbst (unter 0,3 s), in dem
# noch kein Stack laeuft. Aufrufe per docker exec (run.sh) laufen direkt.
if [ "$$" -eq 1 ]; then
    exec python3 -I -S /stop_guard.py "$0" "$@"
fi

# ROS-2-Basis
source "/opt/ros/${ROS_DISTRO:-jazzy}/setup.bash"

# micro-ROS Agent Workspace (nur bei Source-Build vorhanden)
if [ -f /opt/microros_ws/install/setup.bash ]; then
    source /opt/microros_ws/install/setup.bash
fi

# Projekt-Workspace (nach colcon build)
if [ -f /ros2_ws/install/setup.bash ]; then
    source /ros2_ws/install/setup.bash
fi

# ALSA-softvol-Konfiguration fuer Software-Lautstaerkeregelung (MAX98357A hat keinen HW-Mixer)
if [ ! -f /etc/asound.conf ]; then
    cat > /etc/asound.conf <<'ALSA_EOF'
pcm.softvol {
    type softvol
    slave.pcm "plughw:CARD=sndrpihifiberry"
    control.name "SoftMaster"
    control.card 0
}

pcm.!default {
    type plug
    slave.pcm "softvol"
}

ctl.!default {
    type hw
    card 0
}
ALSA_EOF
fi

# openwakeword-Modelle sicherstellen (Fallback falls im Image fehlend)
# Paketpfad ohne Import ermitteln (venv /opt/amr_venv)
OWW_DIR=$(python3 -c "import importlib.util as u; s = u.find_spec('openwakeword'); print(s.submodule_search_locations[0] if s else '')" 2>/dev/null || true)
OWW_MODEL_DIR="$OWW_DIR/resources/models"
if [ -n "$OWW_DIR" ] && [ ! -f "$OWW_MODEL_DIR/hey_jarvis_v0.1.onnx" ]; then
    echo ">>> openwakeword-Modelle nicht gefunden, lade herunter..."
    python3 -c "from openwakeword.utils import download_models; download_models(model_names=['hey_jarvis_v0.1'])" 2>/dev/null || \
        echo ">>> WARNUNG: openwakeword-Modelle konnten nicht geladen werden"
fi

exec "$@"

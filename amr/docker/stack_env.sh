# shellcheck shell=bash disable=SC2034
# =============================================================================
# Stack-Auswahl fuer run.sh und verify.sh (Arbeitspaket WP-J)
#
# AMR_STACK=humble (Standard, Betriebsstand bis J6) oder AMR_STACK=jazzy.
# Setzt AMR_COMPOSE_FILE, AMR_CONTAINER, AMR_IMAGE und AMR_OTHER_CONTAINER.
# Beide Container nutzen dieselben Geraete, das Host-Netz und Domain 0;
# amr_stack_exclusive bricht ab, wenn der jeweils andere laeuft.
# Wird mit "source" eingebunden, nicht direkt ausgefuehrt.
# =============================================================================

AMR_STACK="${AMR_STACK:-humble}"
case "$AMR_STACK" in
    humble)
        AMR_COMPOSE_FILE="docker-compose.yml"
        AMR_CONTAINER="amr_ros2"
        AMR_IMAGE="amr-ros2-humble:latest"
        AMR_OTHER_CONTAINER="amr_ros2_jazzy"
        ;;
    jazzy)
        AMR_COMPOSE_FILE="docker-compose.jazzy.yml"
        AMR_CONTAINER="amr_ros2_jazzy"
        AMR_IMAGE="amr-ros2-jazzy:latest"
        AMR_OTHER_CONTAINER="amr_ros2"
        ;;
    *)
        echo "FEHLER: AMR_STACK='$AMR_STACK' unbekannt (erlaubt: humble, jazzy)" >&2
        exit 1
        ;;
esac

amr_stack_exclusive() {
    if docker ps --format '{{.Names}}' | grep -q "^${AMR_OTHER_CONTAINER}\$"; then
        echo "FEHLER: Container $AMR_OTHER_CONTAINER laeuft noch (AMR_STACK=$AMR_STACK gewaehlt)." >&2
        echo "  Es darf nur ein Stack laufen (gleiche Geraete, Host-Netz, Domain 0)." >&2
        echo "  Erst stoppen: docker stop $AMR_OTHER_CONTAINER" >&2
        exit 1
    fi
}

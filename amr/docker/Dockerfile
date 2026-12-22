# =============================================================================
# ROS 2 Jazzy Docker Image fuer AMR auf Raspberry Pi 5 (Debian Trixie)
# Einzige Laufzeitumgebung seit der Umstellung vom 20.12.2026 (WP-J,
# docs/plan/arbeitspaket-jazzy-migration.md). Humble ist entfernt; letzter
# Humble-Stand im Git-Verlauf: Commit b45ada5.
#
# Basis: ros:jazzy-ros-base (Ubuntu 24.04, Python 3.12, amd64 und arm64),
# per Digest festgelegt (Multi-Arch-Index, abgefragt 20.12.2026). Neuer
# Digest nur bewusst eintragen und im Protokoll vermerken.
#
# Besonderheiten:
#   - micro-ROS Agent aus Zweig jazzy (kein apt-Paket fuer arm64/amd64)
#   - Python-Pakete in /opt/amr_venv (venv mit --system-site-packages, E-J3),
#     weil Ubuntu 24.04 das System-Python als extern verwaltet kennzeichnet
#   - numpy<2 als pip-Constraint: cv_bridge (apt) nutzt das System-NumPy 1.26
#   - openwakeword 0.6.0 ohne Abhaengigkeitsaufloesung (tflite-runtime hat
#     kein cp312-aarch64-Wheel); Laufzeitabhaengigkeiten einzeln
# =============================================================================

FROM ros:jazzy-ros-base@sha256:72ddfbf080e5aa3f12270626523dbfd8f38a2becb494ef19d40850196bf33adb

ENV DEBIAN_FRONTEND=noninteractive
ENV ROS_DISTRO=jazzy

# ---------------------------------------------------------------------------
# 1. ROS-2-Pakete + GUI-Komponenten fuer RViz2
# ---------------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-rviz2 \
    ros-jazzy-rqt \
    ros-jazzy-rqt-common-plugins \
    ros-jazzy-nav2-bringup \
    ros-jazzy-slam-toolbox \
    ros-jazzy-rplidar-ros \
    ros-jazzy-cv-bridge \
    ros-jazzy-v4l2-camera \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-venv \
    python3-numpy \
    python3-matplotlib \
    python3-opencv \
    usbutils \
    alsa-utils \
    mpg123 \
    nano \
    iputils-ping \
    git \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
# 2. micro-ROS Agent aus Source (ros-jazzy-micro-ros-agent gibt es nicht)
# ---------------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
    && rm -rf /var/lib/apt/lists/* && \
    mkdir -p /opt/microros_ws/src && \
    cd /opt/microros_ws && \
    . /opt/ros/jazzy/setup.sh && \
    git clone -b jazzy https://github.com/micro-ROS/micro-ROS-Agent.git src/micro-ROS-Agent && \
    git clone -b jazzy https://github.com/micro-ROS/micro_ros_msgs.git src/micro_ros_msgs && \
    git -C src/micro-ROS-Agent rev-parse HEAD > /opt/microros_ws/agent_commit.txt && \
    git -C src/micro_ros_msgs rev-parse HEAD > /opt/microros_ws/msgs_commit.txt && \
    apt-get update && \
    rosdep install --from-paths src --ignore-src -y --skip-keys=micro_ros_msgs && \
    rm -rf /var/lib/apt/lists/* && \
    colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release && \
    rm -rf build log src/*/.git

# ---------------------------------------------------------------------------
# 3. rosdep initialisieren (falls nicht bereits geschehen)
# ---------------------------------------------------------------------------
RUN if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then \
        rosdep init; \
    fi && \
    rosdep update --rosdistro=$ROS_DISTRO

# ---------------------------------------------------------------------------
# 4. Workspace-Verzeichnis vorbereiten
# ---------------------------------------------------------------------------
RUN mkdir -p /ros2_ws/src

# ---------------------------------------------------------------------------
# 5. Shell-Konfiguration
# ---------------------------------------------------------------------------
RUN echo "# ROS 2 Jazzy" >> /root/.bashrc && \
    echo "source /opt/ros/jazzy/setup.bash" >> /root/.bashrc && \
    echo "" >> /root/.bashrc && \
    echo "# micro-ROS Agent Workspace" >> /root/.bashrc && \
    echo "if [ -f /opt/microros_ws/install/setup.bash ]; then" >> /root/.bashrc && \
    echo "    source /opt/microros_ws/install/setup.bash" >> /root/.bashrc && \
    echo "fi" >> /root/.bashrc && \
    echo "" >> /root/.bashrc && \
    echo "# Projekt-Workspace" >> /root/.bashrc && \
    echo "if [ -f /ros2_ws/install/setup.bash ]; then" >> /root/.bashrc && \
    echo "    source /ros2_ws/install/setup.bash" >> /root/.bashrc && \
    echo "fi" >> /root/.bashrc && \
    echo "" >> /root/.bashrc && \
    echo "cd /ros2_ws" >> /root/.bashrc

# ---------------------------------------------------------------------------
# 5b. Python-Abhaengigkeiten in einer venv (E-J3)
#     --system-site-packages: rclpy, cv_bridge, numpy und opencv aus apt
#     bleiben sichtbar. Die Startskripte der my_bot-Knoten tragen den
#     Interpreter, mit dem colcon laeuft (/usr/bin/python3, apt-colcon);
#     deshalb steht die site-packages der venv zusaetzlich in PYTHONPATH.
#     ROS haengt seine Pfade beim source davor, die venv bleibt dahinter.
#     hailort laeuft weiter nur auf dem Host (host_hailo_runner.py).
# ---------------------------------------------------------------------------
ENV VIRTUAL_ENV=/opt/amr_venv
ENV PATH=/opt/amr_venv/bin:$PATH
ENV PYTHONPATH=/opt/amr_venv/lib/python3.12/site-packages
ENV PIP_CONSTRAINT=/opt/amr_venv/constraints.txt

RUN python3 -m venv --system-site-packages /opt/amr_venv && \
    echo "numpy<2" > /opt/amr_venv/constraints.txt && \
    pip install --no-cache-dir \
        websockets \
        google-genai \
        python-can \
        pyusb \
        gTTS \
        onnxruntime \
        faster-whisper \
        scipy \
        scikit-learn \
        requests \
        tqdm && \
    pip install --no-cache-dir --no-deps openwakeword==0.6.0

# openwakeword-Modelle herunterladen (hey_jarvis Wake-Word)
RUN python3 -c "from openwakeword.utils import download_models; download_models(model_names=['hey_jarvis_v0.1'])"

WORKDIR /ros2_ws

COPY amr/docker/entrypoint.sh /entrypoint.sh
COPY amr/docker/stop_guard.py /stop_guard.py
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]

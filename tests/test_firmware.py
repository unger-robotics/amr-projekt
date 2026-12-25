"""Echte Firmware-Header mit nachgebildetem I2C- und CAN-Controller und virtueller Uhr testen."""

import re
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).parent / "firmware"
MCU = HERE.parents[1] / "amr" / "mcu_firmware"


@pytest.mark.parametrize("node", ["sensor_node", "drive_node"])
def test_firmware(node, tmp_path):
    binary = tmp_path / node
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-I",
            str(HERE),
            "-I",
            str(MCU / "common"),
            "-I",
            str(MCU / node / "include"),
            str(HERE / f"{node}.cpp"),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([binary], check=True, timeout=10)


@pytest.mark.parametrize("node", ["sensor_node", "drive_node"])
def test_topics_only_via_ros_topics(node):
    """Direkt angelegte Topics haetten wieder 1 s Wartezeit und zehn Empfangspuffer."""
    source = (MCU / node / "src" / "main.cpp").read_text()
    assert not re.search(r"\brclc_(publisher|subscription)_init", source)
    assert "amr::ros::linkHeartbeat();" in source

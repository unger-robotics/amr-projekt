#!/bin/bash
# Nur Mac. In einen eigenen Ordner kopieren und dort aufrufen:
#   ./bauen.sh <.../micro_ros_platformio eines gebauten Knotens> <.../amr/mcu_firmware/common>
#   ./uhr alt|neu suchruf|verbindungsaufbau <ns je Uhrenaufruf>
set -e
M=$1
C=$M/build/mcu/src/Micro-XRCE-DDS-Client
U=$M/build/mcu/src/micro-CDR
INC="-I$M/libmicroros/include -I$C/include -I$C/src/c -I$U/include -I$U/src/c"
mkdir -p obj
for f in "$C"/src/c/util/ping.c \
    "$C"/src/c/profile/transport/custom/custom_transport.c \
    "$C"/src/c/profile/transport/stream_framing/stream_framing_protocol.c \
    "$C"/src/c/core/serialization/*.c "$C"/src/c/core/session/*.c \
    "$C"/src/c/core/session/stream/*.c "$C"/src/c/core/log/log.c \
    "$U"/src/c/common.c "$U"/src/c/types/*.c; do
    o=$(echo "${f#"$M"/build/mcu/src/}" | tr '/' '_')
    cc -c -O1 -w -fexceptions $INC "$f" -o "obj/$o.o" &
done
c++ -std=c++17 -O2 -w -Inachbildung "-I$2" $INC -c uhr.cpp -o obj/uhr.o &
wait
c++ obj/*.o -o uhr

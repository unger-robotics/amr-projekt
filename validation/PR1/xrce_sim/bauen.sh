#!/bin/zsh
# Nur macOS (Mac). In einen leeren Ordner kopieren, dort ausfuehren. M = .../micro_ros_platformio
# eines gebauten Knotens (.pio/libdeps/<env>/), C = amr/mcu_firmware/common:
#   ./bauen.sh $M/build/mcu $M/libmicroros/include            && ./obj_sim einzel   # Bibliothek pur
#   ./bauen.sh $M/build/mcu $M/libmicroros/include wrap neu $C && ./neu_sim einzel   # mit Rueckfrage
set -e
S=$1/src; I=$2; C=$S/Micro-XRCE-DDS-Client; R=$S/rmw-microxrcedds/rmw_microxrcedds_c/src; U=$S/micro-CDR
O=${4:-obj}; mkdir -p $O
T=$(ls $S/rmw/rmw/src/time.c)
inc=(-I$I -I$C/include -I$C/src/c -I$U/include -I$U/src/c -I$R -I$S/rcutils/include)
src=($C/src/c/core/serialization/*.c $C/src/c/core/session/*.c $C/src/c/core/session/stream/*.c $C/src/c/core/log/log.c
     $C/src/c/profile/transport/custom/custom_transport.c $C/src/c/profile/transport/stream_framing/stream_framing_protocol.c
     $U/src/c/common.c $U/src/c/types/*.c
     $R/{types,memory,callbacks,utils,identifiers,rmw_publish,rmw_take,rmw_wait,rmw_get_implementation_identifier}.c
     $R/rmw_microros/{timing,time_sync}.c $T)
N=uxr_update_output_stream_heartbeat_timestamp
for f in $src; do d=(); [[ $3 == wrap && $f == */output_reliable_stream.c ]] && d=(-D$N=__real_$N); [[ $3 == wrap && $f == */session/session.c ]] && d=(-D$N=__wrap_$N); cc -c -O1 -w $d $inc $f -o $O/${${f:h}:t}_${f:t:r}.o & done
[[ $3 == wrap ]] && w=(-DWRAP -I$5) || w=()
c++ -std=c++17 -O1 -w $w $inc -c sim.cpp -o $O/sim.o &
wait
c++ $O/*.o -o ${O}_sim

#!/bin/bash
# cseg.sh pc|26 TOTAL RATE WORKER WORKERS : render and encode a credits film in 1200-frame parts
set -e; w=$1; D=/tmp/claude-1000/s/042814241582/scratchpad; cd /home/kaito/.cache/bioshock_ar_tmp/last
export WINEPREFIX=$D/bink/pfx WINEDEBUG=-all WINEDLLOVERRIDES="mscoree=;mshtml=;winemenubuilder.exe="; unset DISPLAY WAYLAND_DISPLAY GOTO
k=0; for ((a=0;a<$2;a+=1200)); do b=$((a+1200)); ((b>$2)) && b=$2; n=$(printf 'c%s_%05d' $w $a); if ((k++ % $5 == $4)) && [ ! -f $n.ok ]; then
 python3 credits_ar.py $w avi $a $b $n.avi; wine $D/rad_x/radvideo64.exe binkc $n.avi $n.bik /Bink1Old /D$3 /M3 /NoSound /O '/#'; rm -f $n.avi; echo $((b-a)) > $n.ok; date +%T; fi; done

#!/bin/bash
# enc.sh NAME RATE VF : decode the original, apply the filter, encode Bink 1, put the original sound back, decode again with the game's dll is done by chk.py
set -e; N=$1; D=/tmp/claude-1000/s/042814241582/scratchpad; W=/home/kaito/.cache/bioshock_ar_tmp/last; B="/home/kaito/.local/share/Steam/steamapps/common/BioShock Remastered/ContentBaked/pc/BinkMovies"; cd $W
[ -f $N.avi ] || ffmpeg -nostdin -v error -y -i "$B/$N.bik" -vf "$3,tpad=stop=1:stop_mode=clone" -c:v rawvideo -pix_fmt bgr24 -an $N.avi
export WINEPREFIX=$D/bink/pfx WINEDEBUG=-all WINEDLLOVERRIDES="mscoree=;mshtml=;winemenubuilder.exe="; unset DISPLAY WAYLAND_DISPLAY GOTO
wine $D/rad_x/radvideo64.exe binkc $N.avi $N.v.bik /Bink1Old /D$2 /M3 /NoSound /O '/#'
python3 -I "/home/kaito/Downloads/bioshhock 1/BioShock_AR/tools/bink_frames/mux.py" "$B/$N.bik" $N.v.bik $N.new.bik; ls -l $N.new.bik $N.avi

#!/bin/bash
cd /home/user/pixellore
ls scripts/*.json | xargs -P 3 -I{} bash -c 'f={}; b=$(basename $f .json); [ -f out/$b.mp4 ] && [ "$b" != "01_puckman" ] && exit 0; python3 make_video.py $f out/$b.mp4 >> out/render.log 2>&1'
echo DONE >> out/render.log

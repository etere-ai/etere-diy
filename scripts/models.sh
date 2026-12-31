#!/bin/zsh
# Makes the models of hardware/models.py small enough for a page: scripts/models.sh <folder with their .glb>
# Needs @gltf-transform/cli, in the folder of GLTF if it is not on the path.
set -e
cd "${0:A:h}/.."
tool=${GLTF:-gltf-transform} out=simulator/hardware/models
mkdir -p $out
for f in $1/*.glb; do
    "$tool" optimize $f $out/${f:t} --compress meshopt --join false --flatten false --palette false --instance false \
        --simplify true --simplify-ratio 0 --simplify-error 0.0012 --texture-compress webp > /dev/null 2>&1 &
    (( ${#jobstates} < 3 )) || wait ${${(v)jobstates[(R)running*]##*:}%%=*} 2>/dev/null || wait
done
wait
node hardware/pins.mjs
du -sh $out

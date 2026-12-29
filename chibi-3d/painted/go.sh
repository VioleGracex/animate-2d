# bash go.sh [parts...]; the face needs the hair, everything else is independent
t=$SECONDS; h=; rest=
for p in "$@"; do case $p in hair|face) h="$h $p";; *) rest="$rest $p";; esac; done
( for p in $h; do python build.py $p || exit 1; done ) & a=$!
( [ -z "$rest" ] || python build.py $rest ) & b=$!
wait $a && wait $b && python glb.py && mkdir -p ../public/_t/p && cp celesia.glb work/target_*.png ../public/_t/p/ && echo "took $((SECONDS-t))s"

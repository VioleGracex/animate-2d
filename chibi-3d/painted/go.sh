# bash go.sh [parts...]: hair face ll lr bow wear. The first build needs all of them.
# wear = jacket, collar, cuffs, shirt, skirt, hands (wear.py shapes and drapes them, wearpaint.py paints them)
t=$SECONDS; h=; w=; rest=
for p in "$@"; do case $p in hair|face) h="$h $p";; wear) w=1;; *) rest="$rest $p";; esac; done
( for p in $h; do python build.py $p || exit 1; done ) & a=$!
( [ -z "$rest" ] || python build.py $rest ) & b=$!
( [ -z "$w" ] || { python wear.py $NODRAPE && python wearpaint.py; } ) & c=$!
wait $a && wait $b && wait $c && python glb.py && mkdir -p ../public/_t/p && cp celesia.glb work/target_*.png ../public/_t/p/ && echo "took $((SECONDS-t))s"

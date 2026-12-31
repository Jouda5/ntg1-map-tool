#!/bin/sh
# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
# run2.sh NAME ISO OUT ROUTES VARIANTS PARALLEL [QUICK]: one swbatch2 batch, detached; log logs/NAME.log ends with an EXIT line
HERE=$(cd "$(dirname "$0")" && pwd)
cd "${NTG1_POC_DIR:-$HOME/.cache/ntg1/scratch/swnum}" && mkdir -p logs || exit 1
[ -n "$7" ] && export QUICK=1
python3 "$HERE/swbatch2.py" "$2" "$3" "$4" "$5" "$6" >> logs/$1.log 2>&1
echo "EXIT $? $(date '+%F %T')" >> logs/$1.log

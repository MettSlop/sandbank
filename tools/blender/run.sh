#!/bin/sh
# tools/blender/run.sh script.py [args]         quick test render (keep it small: <= 512 px, <= 32 samples)
# FINAL=1 tools/blender/run.sh script.py [args] full quality; waits for its turn, one at a time
PY=${BPY:-/tmp/claude-0/s/573159187618/scratchpad/bl/bin/python}
if [ -n "$FINAL" ]; then exec flock /tmp/sandbank-render.lock nice -n 5 "$PY" "$@"; else exec "$PY" "$@"; fi

#!/usr/bin/env bash
# Ensemble closed-loop iteration: perform_ensemble -> replace_midi per track -> render stems -> sum -> ensemble_compare.
# usage: iterate_ensemble.sh PIECE_DIR ALIGNED MACRO MODELS MAP PREV NEW TO_BAR OFFSET REF_WAV REF_T0 REF_T1 [extra perform args]
set -e
P="$1"; AL="$2"; MAC="$3"; MOD="$4"; MAP="$5"; PREV="$6"; NEW="$7"; TOBAR="$8"; OFF="$9"; REFW="${10}"; RT0="${11}"; RT1="${12}"; shift 12; EXTRA="$@"
ROOT="A:/PROYECTOS/OPENCODE/Reaper Manager"; cd "$ROOT"
mkdir -p "$P/gen/$NEW" "$P/meas"
CORR=(); [ -f "$P/gen/corr_${PREV}.json" ] && CORR=(--corr "$P/gen/corr_${PREV}.json")
python scripts/emulation/perform_ensemble.py "$AL" "$MAC" "$MOD" "$MAP" "$P/gen/$NEW" --offset "$OFF" "${CORR[@]}" $EXTRA > "$P/gen/$NEW/log.txt"
STEMS=""
for f in "$P/gen/$NEW"/*.json; do
  python - "$f" > tmp/rep.json <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); it = dict(d['item'])
print(json.dumps({'type': 'replace_midi', 'track': d['track'], 'midi': [it]}))
EOF
  node ./bin/reaper-manager.js send tmp/rep.json --timeout 120000 | grep -q '"ok": true' || { echo "replace failed $f"; exit 1; }
  T=$(python -c "import json,sys; print(json.load(open(sys.argv[1]))['track'])" "$f")
  STEMS="$STEMS\"$T\","
done
STEMS="[${STEMS%,}]"
echo "{\"type\":\"render_audio\",\"from_bar\":1,\"to_bar\":$TOBAR,\"tail_ms\":2000,\"dir\":\"$P/renders/$NEW\",\"name\":\"st\",\"stems\":$STEMS}" > tmp/r.json
node ./bin/reaper-manager.js send tmp/r.json --timeout 900000 | grep -q '"ok": true' || { echo "render failed"; exit 1; }
python - "$P/renders/$NEW" "$P/renders/${NEW}_mix.wav" <<'EOF'
import sys, glob, numpy as np, soundfile as sf
fs = sorted(glob.glob(sys.argv[1] + '/st_*.wav')); acc = None
for f in fs:
    x, sr = sf.read(f, always_2d=True)
    acc = x if acc is None else acc[:len(x)] + x[:len(acc)]
sf.write(sys.argv[2], acc, sr, subtype='PCM_24')
EOF
RT0P=$(python -c "print($RT0 + $OFF)")
CI=(); [ -f "$P/gen/corr_${PREV}.json" ] && CI=(--corr-in "$P/gen/corr_${PREV}.json")
python scripts/emulation/ensemble_compare.py "$REFW" "$RT0" "$RT1" "$P/renders/${NEW}_mix.wav" "$RT0P" "${CI[@]}" --corr-out "$P/gen/corr_${NEW}.json"

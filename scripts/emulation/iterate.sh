#!/usr/bin/env bash
# One closed-loop iteration for a piece: perform (with previous corrections) -> replace_midi -> render -> measure -> compare.
# usage: iterate.sh PIECE_DIR REF_FEAT CLEAN_NOTES MODELS ITER_PREV ITER_NEW TO_BAR "TRACK1|TRACK2|..." [extra perform args]
set -e
P="$1"; F="$2"; C="$3"; MOD="$4"; PREV="$5"; NEW="$6"; TOBAR="$7"; TRACKS="$8"; shift 8; EXTRA=("$@")
ROOT="A:/PROYECTOS/OPENCODE/Reaper Manager"; cd "$ROOT"
mkdir -p "$P/gen/$NEW" "$P/meas"
IFS='|' read -ra TR <<< "$TRACKS"
STEMS=""
for tr in "${TR[@]}"; do
  u=${tr// /_}
  CORR=(); [ -f "$P/gen/corr_${PREV}_$u.json" ] && CORR=(--corr "$P/gen/corr_${PREV}_$u.json")
  python scripts/emulation/${PERFORM:-perform.py} "$F" "$MOD" "$tr" "$P/gen/$NEW/$u.json" "${CORR[@]}" "${EXTRA[@]}" > /dev/null
  python - "$P/gen/$NEW/$u.json" "$tr" > tmp/rep.json <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); it = dict(d['item']); it['cc_shape'] = 'linear'
print(json.dumps({'type': 'replace_midi', 'track': sys.argv[2], 'midi': [it]}))
EOF
  node ./bin/reaper-manager.js send tmp/rep.json --timeout 120000 | grep -q '"ok": true' || { echo "replace failed $tr"; exit 1; }
  STEMS="$STEMS\"$tr\","
done
STEMS="[${STEMS%,}]"
echo "{\"type\":\"render_audio\",\"from_bar\":1,\"to_bar\":$TOBAR,\"tail_ms\":2000,\"dir\":\"$P/renders\",\"name\":\"$NEW\",\"stems\":$STEMS}" > tmp/r.json
node ./bin/reaper-manager.js send tmp/r.json --timeout 900000 | grep -q '"ok": true' || { echo "render failed"; exit 1; }
for tr in "${TR[@]}"; do
  u=${tr// /_}
  python scripts/emulation/${FEAT:-ref_features.py} "$P/renders/${NEW}_$tr.wav" "$C" "$P/meas/${NEW}_$u.json" > /dev/null 2>&1
  CI=(); [ -f "$P/gen/corr_${PREV}_$u.json" ] && CI=(--corr-in "$P/gen/corr_${PREV}_$u.json")
  echo "== $tr ($NEW)"
  python scripts/emulation/compare.py "$F" "$P/meas/${NEW}_$u.json" "$P/gen/$NEW/$u.json" "${CI[@]}" --corr-out "$P/gen/corr_${NEW}_$u.json" --timing --quiet
done

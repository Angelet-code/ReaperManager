#!/bin/bash
# usage: cycle_v8.sh NAME [--prev PREFIX] [build_pachelbel_v8.py args...]
# Build the v8 take, overwrite take "v8" on SSO SVN (midi_takes.py add --replace), render NAME, measure
# (micro_compare, expressive_compare, metrics_vs_ref), corrections to gen/v8/corr_NAME (v4_corr + v7_corr + v8_vibcorr).
set -e
cd "A:/PROYECTOS/OPENCODE/Reaper Manager"
P="A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel"; G="$P/gen/v8"; R="$P/renders"; MS="$P/meas/v8"; N=$1; shift
PREV=""; if [ "$1" = "--prev" ]; then PREV="$2"; shift 2; fi
mkdir -p "$MS" "$G"
f="$R/${N}_SSO SVN.wav"
if [ -z "$MEASURE_ONLY" ]; then
[ -e "$f" ] && { echo "exists: $f"; exit 1; }
X=(); [ -n "$PREV" ] && X=(--corr "$PREV")
VC=(); [ -n "$PREV" ] && [ -e "${PREV}_vib8.json" ] && VC=(--vib-corr "${PREV}_vib8.json")
python scripts/emulation/v8/build_pachelbel_v8.py "$G/SSO_$N.json" "${X[@]}" "${VC[@]}" "$@" | cut -c1-400
echo "$PREV $*" > "$G/args_$N.txt"
python scripts/emulation/midi_takes.py add "SSO SVN" "v8" "$G/SSO_${N}_take.json" --replace | tail -5
python -c "import json,sys; json.dump({'type':'render_audio','from_bar':1,'to_bar':12,'tail_ms':2500,'dir':sys.argv[1],'name':sys.argv[2],'stems':['SSO SVN']},open(sys.argv[3],'w'))" "$R" "$N" "$G/render_$N.json"
id=$(node ./bin/reaper-manager.js send "$G/render_$N.json" --timeout 900 2>&1 | grep -o 'cmd-[0-9a-f-]*' | head -1)
for i in $(seq 1 200); do r=$(ls .reaper-manager/state/responses/*$id* 2>/dev/null | head -1); [ -n "$r" ] && break; sleep 3; done
grep -q '"ok":true' "$r" || grep -q '"ok": true' "$r" || { echo "render FAILED"; head -c 400 "$r"; exit 1; }
prev=-1; for i in $(seq 1 60); do s=$(stat -c %s "$f"); [ "$s" = "$prev" ] && break; prev=$s; sleep 2; done
fi
NOTES=reference-audio/analysis/pachelbel_score_0_42.json
python scripts/emulation/fast/micro_compare.py $NOTES "$MS/micro_$N.json" REF=reference-audio/wav/pachelbel_stringspace.wav SSO="$f" --quiet > /dev/null 2>&1
python scripts/emulation/fast/expressive_compare.py $NOTES "$MS/expr_$N.json" REF=reference-audio/wav/pachelbel_stringspace.wav SSO="$f" > "$MS/expr_$N.txt" 2>&1
python scripts/emulation/v4/metrics_vs_ref.py reference-audio/analysis/pachelbel_feat_score_0_42.json $NOTES "$MS/cmp_$N" --ranges slow=0:16,fast=16:45 --skip 27,37 SSO="$f" > "$MS/cmp_$N.txt" 2>&1
grep -E "arrival median|level rms" "$MS/cmp_$N.txt" || true
PV=(); [ -n "$PREV" ] && PV=(--prev "$PREV")
python scripts/emulation/strad/v4_corr.py "$MS/micro_$N.json" "$MS/expr_$N.json" "$MS/cmp_$N/metrics.json" SSO "$G/corr_$N" "${PV[@]}" --no-vib
python scripts/emulation/v7/v7_reg.py "$G/corr_$N"
python scripts/emulation/v7/v7_corr.py "$MS/micro_$N.json" "$MS/expr_$N.json" SSO "$G/corr_$N" "${PV[@]}"
VP=(); [ -n "$PREV" ] && [ -e "${PREV}_vib8.json" ] && VP=(--prev "${PREV}_vib8.json")
python scripts/emulation/v8/v8_vibcorr.py "$MS/expr_$N.json" SSO "$G/SSO_$N.json" "$G/corr_${N}_vib8.json" "${VP[@]}"
SP=(); [ -n "$PREV" ] && SP=(--prev "${PREV}_shift.json")
python scripts/emulation/v7/v7_shift.py "$P/meas/v7/cmp_v6h/metrics.json" "$MS/cmp_$N/metrics.json" "$G/corr_${N}_shift.json" "${SP[@]}"
true

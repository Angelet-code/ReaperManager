# Music Sessions In REAPER (Bridge Reference)

Read this before building, editing, rendering or orchestrating a music session through the bridge
(`build_beat`, `add_midi`, `replace_midi`, Kontakt/SWAM loading, render and measure). Raw JSON commands go
through `node .\bin\reaper-manager.js send <file.json>`.

## Gain Plugins

- `JS: Volume Adjustment` (`JS:Utility/volume`) loads at **+6 dB**. Right after adding it, set
  `Adjustment (dB)` to 0.5 normalized (0 dB; range ±150 dB, so +1.5 dB = 0.505) and `Max Volume (dB)` to
  0.54 (+12 dB headroom). Automate it with `write_envelope` (`fx`, `param`) for section gain rides.
- CC11 on Albion patches is close to the ceiling at 110–112, so raising it gains only about 1 dB. For more,
  ride a bus gain plugin.

## Listening By Measurement

Claude cannot hear, but can render and measure. `{"type":"render_audio","from_bar":1,"to_bar":31,
"tail_ms":3000,"dir":"<abs dir>","name":"mix"}` renders the master (24-bit WAV, ~4x realtime). Add
`"stems":["TRACK",...]` to render each track's output instead (`<name>_<track>.wav`). The project's render
settings and track selection are restored afterwards. Use `--timeout 400000` on `send`. Measure level and
bands per half bar to locate holes, jumps and section balance. For stereo, measure L/R balance,
correlation and side/mid per stem. `{"type":"transport","action":"play","bar":5}` / `"stop"` drives
playback.

## Meter Changes And Saving

`build_beat` `tempo_changes` entries accept `"timesig": [num, denom]` (e.g. `{"bar":105,"bpm":138,"timesig":[7,8]}`);
later bars follow the new meter, and MIDI `beat` offsets stay in quarter notes. `{"type":"save_project"}` saves
the open project; `{"type":"save_project","path":"A:/.../name.rpp"}` writes a copy there without renaming the
tab, so follow it with `open_project` on that path for a new, empty project. Use forward slashes in JSON paths:
the bridge's JSON parser drops backslash escapes.

Load SWAM instruments one per command and keep their windows closed: with several SWAM GUIs floating, REAPER
froze during an autosave (Nov 2026). `add_track_fx`/`load_patch` now hide the floating window after loading.
`{"type":"fx_offline","track":"FL SOLO","fx_match":"SWAM","offline":false}` sets a plugin offline/online. To isolate
an unstable plugin, set suspects offline in a copy of the .rpp (`BYPASS 0 1 0` before its `<VST` block, and
`FLOAT` → `FLOATPOS` to close saved windows), then bring them back one at a time watching the heartbeat.
SWAM defaults to check after loading: Bassoon 3 Transpose -12 (normalized 0.5 = 0), Cello 3 Transpose -12
(0.6667 = 0), French Horn F Transpose -12 (0.93 = 0) and bend ±12 (0.0417 = ±2).

## Re-sending A Tempo Map

`build_beat` adds tempo markers on top of the existing ones. To rebuild a piece's map send it with
`"replace_tempo": true` (and `"replace_markers": true` for project markers), then re-send the MIDI so the notes
land on the new map. The response reports `tempo_markers`.

## Guitar Parts Carry Their Fingering

`build_beat`/`replace_midi`/`add_midi` notes accept `chan` (0-15). For guitar, `chan` 0-5 = string 1-6 (high e
= 0); the Tab Viewer then shows that string/fret instead of guessing. Ample guitars answer on every channel.
A full fingering solver and playability checker (left hand, barres, shifts, right hand) lives in
`A:\CERBATANA\Ableton\2026-11-02 Fantasia San Juan\generator\lib\fretboard.mjs`.

## Folder Tracks Carry MIDI

In REAPER a child track sends its MIDI to the folder parent as well as its audio. A folder parent must
therefore be an empty bus (no instrument, no MIDI items). In `build_beat` specs, open each family with a
dedicated folder track (`WOODS`, `BRASS`, `PERCUSSION`, `STRINGS`…) and never put `folder: 1` on an
instrument track. To fix an existing session: `{"type":"regroup_folders","groups":[{"name":"WOODS",
"color":"#6fb36f","tracks":["FL SOLO","WW LEGATO"]}],"flat":["REV PANORAMIC"]}` (contiguous tracks).

## Instrument Patches (Kontakt Without The UI)

A plugin's full state (e.g. Kontakt with an Albion ONE instrument loaded) can be saved once and recalled
on any track without touching the plugin window. Patches live in
`%APPDATA%\REAPER\FXChains\Reaper Manager\<name>.RfxChain`.

```powershell
# save FX 0 of a track whose patch was loaded by hand
node .\bin\reaper-manager.js send capture.json   # {"type":"capture_patch","track":"HN LEGATO","fx":0,"name":"Albion ONE - Brass Mid - Legato"}
node .\bin\reaper-manager.js send list.json      # {"type":"list_patches"}
node .\bin\reaper-manager.js send load.json      # {"type":"load_patch","track":"X","name":"...","replace":true}
```

`build_beat` and `add_track_fx` accept `{"patch": "<name>"}` as an FX spec. Check `list_patches` before
loading a library by hand. To load a new .nki by hand, Kontakt's browser only lists NKS presets; use
Kontakt `FILE > Load...` and type the .nki path into the Windows dialog for the rest (e.g. Brass legatos).

Captured so far (Nov 2026): Albion ONE `Woods High - Legato/Short`, `Brass Mid - Legato` (horns),
`Brass Low - Long/Short Nasty`, `Trumpets XL - Long/Short`, `Strings - Long/Long Tremolo/Short
Spiccato/Short Staccato Combo/Short Pizzicato`, `Strings High (Octave) - Legato`, `Strings Low XL -
8ves - Long/Short`, `Darwin Percussion Ensemble`; Symphony Series `Timpani`, `Cymbal 1`.

Spitfire Symphony Orchestra (Kontakt, `D:\MÚSICA\SAMPLES KONTAKT\Spitfire Audio - Spitfire Symphony Orchestra`):
- Load from the Kontakt browser (LIBRARY → Spitfire …Orchestra tile → bank dropdown → Instruments → bank), not
  FILE > Load (user's preference).
- "All techniques" patches: latching keyswitches from C-2 (MIDI 0), one key per articulation in strip order.
  The order differs per section, so read the strip of each patch. Violins 1 (key 15 = Pizz confirmed):
  0 Long, 7 Marcato, 8 Spiccato, 9 Short 0'5, 15 Pizz, 22 Tremolo. Violins 2, Violas, Celli (no Sul Tasto):
  0 Long, 6 Marcato, 7 Spiccato, 8 Short 0'5, 14 Pizz, 21 Tremolo. Basses: 0 Long, 4 Marcato, 5 Spiccato,
  6 Short 0'5, 8 Staccato Dig, 11 Pizz. Horns a6: 0 Long, 1 Cuivre, 2 Marcato, 3 Tenuto, 4 Staccato, 6 Rip,
  7 Fall. Timpani: 0 hit, 1 muted, 2 roll, 4/5 swell mf/f; hit zone about 47–75, keys sound an octave lower (key 62 measured at 147 Hz = D3).
- "Performance" patches have no keyswitches: legato by overlap. CC1 dynamics, CC11 expression, CC21 vibrato.
- Captured (`SSO - …`): `Violins 1/2`, `Violas`, `Celli`, `Basses` `- All techniques`, `Violins 1 - Performance`,
  `Flute Solo - Total Performance`, `Horns a6 - All techniques`, `Timpani` (0.6–2.8 MB each).
- A library that is not activated in Native Access saves an empty Kontakt state (~23 KB, no instrument): check
  the `capture_patch` byte count after loading. SSO was activated on Nov 3.
- Spitfire scripts need a running audio device ("INSTRUMENT NOT INITIALISED!"). REAPER showed
  `[audio device closed]` while it was in the background; click its main window to reopen the device.

Articulation facts (Kontakt names C3 = MIDI 60):
- Albion longs: CC1 dynamics, CC11 expression, CC21 vibrato, CC17 release. Shorts: velocity. Legato
  patches are monophonic: overlap notes to slur. `8ves` low strings already double celli + basses an
  octave apart: write one note in the cello register.
- Darwin Percussion Ensemble: Sub hits 24–36, Low hits 40–52, Mid hits 57–67, High hits 71–81, High
  sticks 84–95, Metal 96–107. No timpani.
- Symphony Series Timpani (verified in Kontakt): keyswitch 36 hits, 38 tremolo roll (CC1 dynamics), 40
  cresc, 41 flam (keyswitches sit on white keys; 37 does nothing); 45 plays a damp. Hit keys 48–71 sound
  an octave lower (low D = key 50).
- Symphony Series Cymbal 1 (verified): keyswitch 36 hard / 38 soft mallets; 48 and 50 long hit, 52 and 53
  short (choke), 55 tremolo roll (CC1, use for swells), 57 recorded crescendo, 60–65 velocity layers.
- Never guess a keyswitch from a screenshot at 100%: set Kontakt `VIEW > Zoom 200%`, read the Mapping
  page, then confirm by sending one test note (`add_midi` at bar 1 beat 0.6), `transport` play/stop
  (`{"type":"transport","action":"play","bar":1}`), check which articulation lights up, and `undo`.
- SWAM: CC11 expression as one continuous phrase curve (never dip between slurred notes), CC1 vibrato depth
  (delayed on long notes); overlap = slur, gap = tongued. Velocity on a slurred note sets portamento time
  (Portamento Control = Velocity); on attacked notes it sets attack hardness. The values to use (slur velocity
  by note length, phrase onset and final fall, timing, overlap) are the set the user chose by ear in
  `knowledge/composition/workflows/user-taste.md` R17, implemented by the engine's `modeled` style
  (`src/music/styles/modeled.js`, `src/music/profiles/swam.json`); do not
  restate them here. The earlier recipe (slurs always at 110–120, the final CC11 sunk to ~20) was version A
  of that comparison and was rejected. Check `Transpose` and `Pitch Bend Up/Down` with
  `fx_params` after loading: SWAM French Horn F defaults to Transpose -12 and ±12 bend (set to 0 and ±2,
  normalized Transpose 0.93 = 0). Load one per command.
- Albion longs/legato sample attacks are slow: start notes ~0.04–0.05 beat early, slurred legato notes
  ~0.06–0.1 beat early, so they speak on the beat.


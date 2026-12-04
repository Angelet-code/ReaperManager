# Reaper Manager CLI Reference

Full flag list: `node .\bin\reaper-manager.js --help`. Run `status` first (see `AGENTS.md`).

Use the CLI rather than writing queue JSON by hand.

Color tracks by name:

```powershell
node .\bin\reaper-manager.js color --contains CLICK --color red
```

Color all tracks:

```powershell
node .\bin\reaper-manager.js color --all --color azul
```

Create FX returns and sends from selected tracks:

```powershell
node .\bin\reaper-manager.js returns --count 2 --fx RVerb --from selected
```

Create FX returns without automatically creating sends:

```powershell
node .\bin\reaper-manager.js returns --count 2 --fx RVerb --from none
```

Add FX to selected tracks:

```powershell
node .\bin\reaper-manager.js add-fx --selected --fx RVerb
```

Remove FX from all tracks only when explicitly requested:

```powershell
node .\bin\reaper-manager.js remove-fx --all
```

Delete tracks only when explicitly requested:

```powershell
node .\bin\reaper-manager.js delete-tracks --selected
node .\bin\reaper-manager.js delete-tracks --all
```

Adjust track volume relatively in dB:

```powershell
node .\bin\reaper-manager.js volume --all --db -3
```

Pan tracks:

```powershell
node .\bin\reaper-manager.js pan --selected --pan L35
```

Adjust send levels from matching source tracks, optionally filtered by destination:

```powershell
node .\bin\reaper-manager.js send-volume --selected --dest Reverb --db 2
```

Adjust selected item volume:

```powershell
node .\bin\reaper-manager.js item-volume --selected --db -3
```

Run automatic item gain staging:

```powershell
node .\bin\reaper-manager.js gain-stage --all-items
node .\bin\reaper-manager.js gain-stage --selected-items
node .\bin\reaper-manager.js gain-stage --selected-tracks
node .\bin\reaper-manager.js gain-stage --contains FLAUTA --preview
```

Level selected vocal items into take volume envelopes for pre-compressor gain staging, targeting the -18 dBFS working point with a smooth curve by default:

```powershell
node .\bin\reaper-manager.js vocal-level --selected-items --preview
node .\bin\reaper-manager.js vocal-level --selected-items
node .\bin\reaper-manager.js vocal-level --selected-items --replace-envelope
```

Rebuild clipped peaks (A-SPADE by default, plateau ripple aware) of the first selected item's active take as REAPER sample edits (non-destructive, one undo step). Works on the time selection by default, `--item` for the whole item. The take must have headroom (render it as a new take with lower gain first if it clips at 0 dBFS) and sample edits enabled in Take settings. Needs Python with numpy and scipy:

```powershell
node .\bin\reaper-manager.js declip --preview
node .\bin\reaper-manager.js declip
node .\bin\reaper-manager.js declip --item
```

Mark vocal syllables that sound thin: `LEJOS` (quieter: singer moved away; `--fix` gives back the physically expected proximity bass plus level) or `FUERTE` (louder: shouted; `--fix` only lowers level). Analyses the first selected item's active take (whole item, or `--selection`), drops `PROX n` markers where each correction starts (re-running replaces them) and, with `--fix`, writes take automation on the original take (volume envelope + automated "Proximity EQ" ReaEQ low shelf; `--replace-envelope` to overwrite) or, with `--fix --render`, adds a corrected render as a new take. Refuses to run on a `prox-fix` take. Needs Python with numpy and scipy:

```powershell
node .\bin\reaper-manager.js proximity-detect --preview
node .\bin\reaper-manager.js proximity-detect --fix
node .\bin\reaper-manager.js proximity-detect --fix --amount 0.7 --mic-cm 5
```

Undo the last Reaper Manager action during bench tests:

```powershell
node .\bin\reaper-manager.js undo --count 1
```

List the open project tabs (read-only) and bring another one to the front. Every other command acts on the
active tab, so switch first and check `status` before mutating. Index is 1-based in tab order; `--name` matches
a substring of the tab's file name or path and fails if several tabs match. Switching creates no undo point.

```powershell
node .\bin\reaper-manager.js projects
node .\bin\reaper-manager.js switch-project --index 2
node .\bin\reaper-manager.js switch-project --name "La Forja"
```

Close a tab (same `--index`/`--name` target). A tab with unsaved changes is refused, because REAPER would open a
blocking "save changes?" dialog; pass `--save` to save it first (only for tabs that already have a file). Unsaved
changes are never discarded. The previously active tab comes back to the front afterwards. Only close a tab the
user asked to close.

```powershell
node .\bin\reaper-manager.js close-project --index 2
node .\bin\reaper-manager.js close-project --name "prueba" --save
```

To start a new project in its own tab, use the bridge commands `save_project` with a `path` and then
`open_project` on that path (see `docs/music-sessions.md`).

Set track states:

```powershell
node .\bin\reaper-manager.js track-state --contains VOX --mute on
node .\bin\reaper-manager.js track-state --selected --solo toggle
```

Select tracks:

```powershell
node .\bin\reaper-manager.js select-tracks --contains FLAUTA
node .\bin\reaper-manager.js select-tracks --contains GTR --mode add
node .\bin\reaper-manager.js select-tracks --all --mode remove
```

Rename tracks:

```powershell
node .\bin\reaper-manager.js rename --contains CLICK --prefix REF_
```

Create tracks:

```powershell
node .\bin\reaper-manager.js create-tracks --count 2 --name FX
```

Create a folder from contiguous selected tracks:

```powershell
node .\bin\reaper-manager.js folder --selected --name DRUMS
```

Route tracks to a bus:

```powershell
node .\bin\reaper-manager.js route-to-bus --selected --bus DRUMS --disable-main
```

Bypass or enable FX:

```powershell
node .\bin\reaper-manager.js fx-bypass --selected --fx RVerb --state toggle
```

Read plugin chains and parameters (read-only, no undo point). Without a track filter `fx-list` covers every
track plus the master; `--master` targets only the master. `--fx` matches the shown or original plugin name,
`--slot N` picks the Nth FX in the chain (1-based):

```powershell
node .\bin\reaper-manager.js fx-list
node .\bin\reaper-manager.js fx-list --contains VOX
node .\bin\reaper-manager.js fx-params --contains VOX --fx Pro-C --param thresh
node .\bin\reaper-manager.js fx-params --master --slot 1 --limit 50
```

Set one plugin parameter (one undo point). `--value` takes the value as the plugin displays it
(`-18 dB`, `4:1`, `8 kHz`, `On`); the bridge searches the normalized position that produces it and reports
`before`/`after`. `--normalized 0..1` sets the raw position. The target must resolve to exactly one FX per
track and one parameter (exact name wins over partial); otherwise the error lists the candidates so you can add
`--slot` or `--param-index`:

```powershell
node .\bin\reaper-manager.js fx-set --contains VOX --fx Pro-C --param Threshold --value "-18 dB"
node .\bin\reaper-manager.js fx-set --master --slot 1 --param-index 3 --normalized 0.5
```

Only parameters the plugin exposes to the host can be read or set; meters and plugin UI are not visible.

Create a standard rock session structure. This clears existing tracks by default, so use it only after an explicit destructive request:

```powershell
node .\bin\reaper-manager.js rock-template
```

Translate a simple Spanish request through the local parser:

```powershell
node .\bin\reaper-manager.js ask "Coloreame todas las pistas que contengan la palabra CLICK de rojo"
```

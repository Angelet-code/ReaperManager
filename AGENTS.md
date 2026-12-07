# Reaper Manager Agent Instructions

Local agent-to-REAPER assistant (any coding agent: Claude Code loads this file through `CLAUDE.md`). The user is a sound engineer and writes mix/setup requests in
Spanish; translate them into safe commands sent to REAPER through the local Node CLI. Reply in Spanish,
concise and operational, unless asked otherwise.

## Fast Path For New Chats

If the user asks for a REAPER action, do not start with broad repo exploration. Do this:

1. Run `node .\bin\reaper-manager.js status`.
2. If `heartbeat.bridge` is `running` and the request is clear, execute the matching CLI command immediately.
3. If the bridge is stopped or missing, ask the user to press the `Reaper Manager` toolbar button in REAPER. Do not reinstall unless the user asks for install/repair or the installed bridge is clearly outdated.
4. For simple requests, use one primitive command. For compound requests, use several primitive commands so REAPER undo stays granular.
5. Only inspect source files when adding/changing capabilities, debugging a failure, or when no existing command can satisfy the request. Only inspect `.reaper-manager\queue` after a timeout or suspected stale command.
6. Work on the active REAPER project/tab reported by `status`; do not switch tabs unless the user explicitly asks (`projects` lists tabs, `switch-project --index N | --name X` switches, `close-project` closes only on request and never discards unsaved changes).
7. Summarize what changed and how many tracks/items/sends were affected.

Common direct mappings:

```powershell
node .\bin\reaper-manager.js color --contains orden --color "#d8b4fe"
node .\bin\reaper-manager.js volume --selected --db -3
node .\bin\reaper-manager.js pan --contains GTR --pan L50
node .\bin\reaper-manager.js send-volume --selected --dest Reverb --db 2
node .\bin\reaper-manager.js item-volume --selected --db -3
node .\bin\reaper-manager.js gain-stage --all-items
node .\bin\reaper-manager.js vocal-level --selected-items --preview
node .\bin\reaper-manager.js track-state --contains VOX --mute on
node .\bin\reaper-manager.js select-tracks --contains flauta
node .\bin\reaper-manager.js add-fx --selected --fx RVerb
node .\bin\reaper-manager.js fx-params --contains VOX --fx Pro-C --param thresh
node .\bin\reaper-manager.js fx-set --contains VOX --fx Pro-C --param Threshold --value "-18 dB"
node .\bin\reaper-manager.js undo --count 1
```

`node .\bin\reaper-manager.js ping` checks live bridge response once a heartbeat exists.

## Reference Docs (read only when the task needs them)

- `docs/cli-reference.md`: every CLI command with examples (returns, routing, folders, plugin params, declip,
  proximity-detect, vocal-level, rock-template…). `node .\bin\reaper-manager.js --help` lists all flags.
- `docs/music-sessions.md`: read before building, editing, rendering or orchestrating a music session through
  the bridge: `build_beat` tempo/meter maps, saving projects, render-and-measure, guitar fingering channels,
  folder tracks, Kontakt patches (capture/load), SSO/Albion/Symphony Series/SWAM keyswitches and CC behaviour,
  gain plugins.
- `docs/score-library.md`: 507 real scores (MusicXML) indexed as searchable passages, corpus statistics on
  doubling, melody carriers, forces per dynamic and spacing, and note-by-note measurements of anechoic orchestral
  players. Read before orchestrating; look passages up with `scripts/score-library/query.py` instead of loading
  the catalogue. Measured evidence, not validated by ear.
- `docs/music-engine.md`: the generator in `src/music`. `node scripts/new-piece.mjs` starts a piece; libraries
  are profiles in `src/music/profiles/*.json`; onboard one with `scripts/calibrate-instrument.mjs` (renders
  through REAPER only with the user's OK).

## REAPER Safety Rules

- Treat the currently open REAPER project as live work.
- If `status` shows `heartbeat` `null`, missing, stale or stopped, do not queue mutating commands; ask the user to restart REAPER if needed and press the `Reaper Manager` toolbar button.
- Do not queue mutating commands unless the user requested that specific action.
- Do not execute ambiguous requests. If the source tracks, target tracks, plugin, or routing intent is unclear, ask one concise clarification question.
- Never delete tracks, FX, sends, files, or REAPER configuration unless the user explicitly asks for that destructive action (`remove-fx`, `delete-tracks`, `rock-template` clears tracks).
- The bridge wraps each supported command in one REAPER undo block. For multi-step user requests, prefer multiple focused commands so the user can undo task-by-task instead of one giant undo.
- If a plugin cannot be resolved, report the error instead of guessing a different plugin.
- In music sessions: ask the user to save the project early; edit their live work surgically (dump, delete,
  write) rather than regenerating it; check every build response; load heavy plugins one at a time (SWAM
  froze REAPER).
- Never type into plugin windows during computer use: the keystrokes trigger REAPER shortcuts.

## Plugin Defaults

- Prefer VST3 variants, and stereo variants when available.
- `RVerb` means `VST3:RVerb Stereo (Waves)`.
- The plugin cache is stored at `.reaper-manager\plugin-cache.json`.

## Composition Knowledge

Before composing, arranging, harmonizing, voicing or orchestrating music, read
`knowledge/composition/START-HERE.md` and follow the workflow it routes to (Claude: the
`composition-knowledge` skill does this). `workflows/user-taste.md` overrides book rules. Never read
`index.json` whole; grep it. After editing the vault, run `node scripts/build-knowledge-index.mjs`
(0 errors expected). The source PDFs live in `composition/` (git-ignored); to add a book, follow
`knowledge/composition/_meta/digest-spec.md` then `_meta/synthesis-spec.md`.

## Key Paths

- Bridge state: `.reaper-manager\` (`queue`, `state` = responses + heartbeat, `backups` = installer config backups)
- REAPER resource path: `C:\Users\sagar\AppData\Roaming\REAPER`
- Installed bridge: `%APPDATA%\REAPER\Scripts\Reaper Manager\Reaper Manager Bridge.lua`

## Development

- Run `npm test` after changing JavaScript or command behavior.
- `src/commands.js` is a compatibility facade; command builders live under `src/commands/` by domain;
  shared parsing/validation under `src/core/`.
- The REAPER runtime is `reaper/Reaper Manager Bridge.lua`; split it only when actively refactoring bridge internals.
- Install/repair only when the user asks: `npm run install:reaper` (copies the Lua bridge, registers the
  action, touches `reaper-kb.ini`/`reaper-menu.ini` with backups). If REAPER is open, tell the user to
  restart it once so the action list and toolbar reload.
- This project is intentionally local: keep its instructions in this repo, not in an agent's global
  config, and open future chats from this workspace root so they load.
- Generators and measurement scripts must not fall back silently. No `except: pass`, no default value for data
  that should exist; anything replaced, interpolated or skipped is counted and reported at the end of the run,
  and impossible output fails the run (the music engine's `writeBridgeFiles` already refuses a payload with
  errors). Keep repo paths relative, never `A:\...` absolutes, so scripts run from any checkout.

## How To Read The Rules In This Repo

Validated means "the best found so far, in the context it was tested", not a permanent law. Taste and
performance notes say where and when something was validated; when a new piece or listening contradicts a
rule, ask the user and update the note instead of forcing the old rule. Safety rules above are the
exception: they stay strict.

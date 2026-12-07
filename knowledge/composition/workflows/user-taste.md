---
id: workflow.user-taste
title: The user's validated taste (overrides the books)
aliases: [preferencias del usuario, gusto, criterio del usuario]
domain: workflow
tags: [preferences, precedence, arrangement, midi-expression]
style_scope: universal
use_when: Before writing any music for this user, in any style. Read it with every workflow.
summary: The user is a sound engineer who judges by ear. Each rule here is the best found so far, labelled with its evidence, where it was heard and how far it reaches. Inside that scope it beats any book rule; outside it, it is a strong hint. Write idiomatic parts per instrument, make the MIDI expressive, mark sections with space and contrast, and get the real chart/reference before writing a cover.
sources: ["user feedback sessions Oct–Nov 2026 (Claude memory: music-arrangement-principles, beat-making-preferences)", "A/B on La Forja del Alba bars 52–64 (2026-11-02)", "Fantasía de San Juan and Remanso, guitar (Nov 2026)"]
related: ["[[START-HERE]]", "[[compose-film-cue]]", "[[arrange-modern-song]]", "[[library-translation-table]]"]
---

# The user's validated taste

## How to read this note

"Validated" means **the best found so far, in the context where it was heard**. It is not a permanent law.

- Inside its **scope**, a rule here beats any book rule.
- Outside its scope, treat it as a strong hint, and say so when you rely on it.
- When a new piece or a new listening contradicts a rule, ask the user, then update the rule and its label.
  Do not force the old version, and do not add a new rule without the user hearing it.

Every rule carries one label line:

- **Evidence**: how it was established.
  - *ear*: the user corrected or chose it by listening.
  - *ear (A/B)*: the user picked it from a comparison.
  - *ear + measured*: heard, then checked on renders.
  - *idiom*: playing practice the user confirmed.
- **Heard on**: the piece and date, or "not recorded" when the note never said.
- **Scope**: how far it reaches.
  - *universal*: any style.
  - a style (*groove styles*, *modern production*, *covers*).
  - a library (*SWAM*, *Albion*, *Ample guitar*).
  - a character (*delicate pieces*).

Rule numbers are stable: other notes cite them. R10–R13 moved to the notes where they belong. Their stubs
stay so those references still resolve.

Claude Code may also keep genre-specific feedback in its project memory (`music-arrangement-principles`,
`beat-making-preferences`). This note is the source of truth. When memory gains a style-agnostic rule,
copy it here with its label.

## Writing

- **R1 Choose the instrument for the role first, then write the part the way a player of that instrument
  plays it.**
  - Basses change technique, keys use real voicings with rolls and pedal, and winds breathe.
  - Guitars play riffs, not block chords.
  - "Suena a MIDI" means flat velocity, one articulation or uniform timing.
  - *Evidence: ear, repeated corrections · Heard on: arrangement and beat sessions, Oct 2026 · Scope: universal.*
- **R3 Space and contrast over density.**
  - Silences, drops and elements entering or leaving mark sections better than fills.
  - In non-rock styles, no snare rolls into sections.
  - *Evidence: ear · Heard on: Oct 2026 sessions · Scope: universal; the snare-roll point is for non-rock styles.*
- **R4 Melodies.**
  - Write a repeated motif with variations: long and short notes, rests and dynamics.
  - Rotate the lead between instruments by section while a bed keeps the harmony and low end.
  - *Evidence: ear · Heard on: Oct 2026 sessions · Scope: universal (a preference, not a form).*
- **R5 Scale runs stay in the mode and land the target, usually the tonic, on a strong beat.**
  - *Evidence: ear · Heard on: Oct 2026 sessions · Scope: universal.*
- **R8 Covers: get the real chord chart and check what the reference actually contains before writing.**
  - Never infer major/minor from colour voicings.
  - *Evidence: ear, a wrong-mode cover · Heard on: Oct 2026 · Scope: covers.*
- **R20 Every movement goes somewhere.**
  - Write a home theme that returns, a contrast (key, register, texture) and a prepared climax.
  - A chain of attractive ideas without return was "no sé hacia dónde van". A–B–A' with a dominant-pedal
    retransition was "mucho mejor".
  - *Evidence: ear (before/after) · Heard on: not recorded, Nov 2026 · Scope: universal for
    single-movement pieces.*
- **R21 No out-of-key ornaments.**
  - An ornament or passing note that clashes with what sounds under it (C5 over E7 while G#4 rings) is heard
    as a wrong note.
  - In sustained textures (tremolo, held chords) a non-chord tone needs its own harmony.
  - *Evidence: ear · Heard on: a guitar tremolo piece, Nov 2026 · Scope: universal.*
- **R23 Match the number of ideas to the length.**
  - A ~2-minute piece wants one theme, one accompaniment texture and a plain form: intro – A – A – B – A –
    coda, with B made from the same motif.
  - Seven sections with new textures, a thumb melody, triplets, a borrowed chord and a harmonics coda were
    "demasiada cosa distinta, falta estructura y orden".
  - Save variety for multi-part pieces.
  - *Evidence: ear · Heard on: Remanso, guitar, Nov 2026 · Scope: short pieces (about 2 minutes).*

## Expression and performance

- **R2 Expressive MIDI.**
  - Shape velocity per voice, with the top note singing.
  - Vary note lengths, from legato to dry stabs.
  - Draw smooth CC1/CC11 curves, never stepped (the builder writes linear CC).
  - Add pitch bend or vibrato where the instrument allows.
  - *Evidence: ear, repeated corrections · Heard on: Oct 2026 sessions · Scope: universal.*
- **R18 Dynamics breathe at three levels.** Keep steady only what should be steady (bells, a groove's pulse).
  - **Inside each repeated figure**: an arpeggio rises to its top note and recedes. Equal attacks on every note
    were rejected. The shape is a smooth swell over time.
    - Offsets that alternate note to note (a two-voice p-i-m-i going loud-soft-loud) sounded unrealistic on
      *Remanso*.
    - An even hand with a slight lean to the middle of the bar was approved.
  - **Per phrase**: an arc to the culminating note, following the melodic contour and harmonic tension, with
    softer phrase endings and a slow breath. Repeated figures that all sound the same (tremolos, ostinatos)
    "no terminan de quedar bien".
  - **Pickups belong to the next phrase**: they lean into its downbeat, and the tempo breathes before them.
    Never stall on a pickup and then jump back.
  - *Evidence: ear · Heard on: Fantasía de San Juan and Remanso, guitar, 2026-11-02 · Scope: the principle is
    universal; the figure-level details were heard on Ample classical guitar.*
- **R19 Calibrate velocity to the library before trusting a formula.**
  - Measure the velocity curve and its layer changes, and keep quiet styles in the soft layer.
  - Classical guitar on Ample sounded "fuerte en general" at velocities 80–110. The tremolo trill had to go
    down twice, to about a third of a plucked melody.
  - *Evidence: ear + measured · Heard on: Ample classical guitar, Nov 2026 · Scope: the method is universal;
    the numbers are Ample guitar.*
- **R22 No automatic expressive effects the score did not ask for.**
  - Auto slides and glissandi on big leaps were "muy raros". Add them only where marked.
  - Plugin defaults are effects nobody chose either. A fresh Ample Guitar L has Auto Mod on, and a mod wheel
    held over an arpeggio made everything waver.
  - Know what each setting does and choose it for the piece and section. Do not inherit defaults or the last
    piece's values (see [[guitar-ample-performance]] R7).
  - *Evidence: ear · Heard on: guitar pieces, Nov 2026 · Scope: universal; the examples are Ample guitar.*
- **R24 When a piece asks for delicacy**, this recipe got "bastante mejor, así se queda":
  - soft dynamics, with the melody singing about 5 dB over an even accompaniment;
  - a softened attack and natural release tails;
  - smooth tempo ramps (±2–3 %);
  - no vibrato over the arpeggio.
  - It is the recipe for that character, not a default for every piece.
  - *Evidence: ear · Heard on: Remanso, calm guitar arpeggio, Nov 2026 · Scope: delicate pieces.*

## Groove and production

- **R6 Groove is one band**: shared swing and drift, and the bass locked to the kick.
  - *Evidence: ear · Heard on: beat sessions, Oct 2026 · Scope: groove styles (band, beats).*
- **R14 Swing on the 8th grid.**
  - Lay the hats back by about 5 ms and the snare by about 6 ms, never pushed.
  - Lock the bass to the kick.
  - *Evidence: ear · Heard on: beat sessions, Oct 2026 · Scope: swung groove styles. The ms values are a
    starting point.*
- **R7 Avoid low sine pads and pure-sine basses (mud).** Prefer real multisampled instruments.
  - *Evidence: ear · Heard on: Oct 2026 · Scope: modern production.*
- **R9 Audible, musical FX moves**: filter sweeps, delay throws, reverse cymbals. Avoid subtle noise risers.
  - *Evidence: ear · Heard on: Oct 2026 · Scope: modern production.*

## Orchestral balance and playing

- **R15 Balance with the performance, not with faders.**
  - Relative level depends on the section and on each line's role (melody, countermelody, bed). Set it per
    section in the MIDI: CC1/CC11 on long notes, velocity on shorts.
  - Measure stems per segment. As a starting point:
    - an exposed solo sits about +5 dB over its bed;
    - a countermelody sits about 3 dB under the melody;
    - a section melody in a tutti sits about 4 dB under the bed.
  - Lower the heavy bed (low strings, low brass, percussion, piano) before raising melodies.
  - Don't double a section with its own soloist.
  - Place dry modelled soloists (SWAM) in a room at a stage distance, so they match the sampled orchestra.
  - *Evidence: ear + measured · Heard on: orchestral pieces, Nov 2026 (not recorded which) · Scope: orchestral
    mock-ups. The dB values are a guide.*
- **R16 Idiomatic stamina and speed.**
  - Winds and brass breathe: a phrase that is too long gets a breath at its best point.
  - Solo strings change bow by dynamic: about 4 s at f, about 10 s at pp.
  - Horns and trumpets rest after high or long passages.
  - Basses don't play fast figures in the low register.
  - The tuba plays no short notes below D2.
  - Timpani use at most 4 drums per passage, with time to retune.
  - *Evidence: idiom, confirmed by the user · Heard on: not recorded · Scope: orchestral writing.*
- **R17 Measured performance shape for modelled soloists and Albion sections.**
  - The user chose B ("la medida") in an A/B on *La Forja del Alba*, bars 52–64: solo violin SWAM over Albion
    string legato.
  - The B values came from professional reference MIDI; see [[_performance]]. **They were validated as a set
    (B against A), not change by change.**
  - **SWAM slur velocity** sets the portamento time and depends on the slurred note's length:
    - about 110 for notes under 0.25 s;
    - about 98 for 0.25–0.5 s;
    - about 88 for 0.5 s or more;
    - ±6, and 4 lower on strings;
    - the solo horn never below 100, because its portamento reaches 2.4 s.
  - **SWAM phrase in CC11:**
    - the curve starts moving 150 ms (winds) or 120 ms (strings) before the first note-on, from 60 % of the
      target;
    - it reaches the target 90/110 ms after the note-on;
    - the phrase arc peaks early, at about 0.37 of the phrase;
    - the final fall is short, about 22 points over the last 240/300 ms, and the note-off does the rest.
      Don't sink it to the floor.
  - **SWAM timing and overlap:**
    - human timing of about ±24 ms (triangular);
    - slur overlap that varies between 28 and 50 ms.
  - **Albion longs and legato:**
    - the CC1 dynamic layer about 16 % lower (0.78·v + 6);
    - phrase CC11 8 points higher to give the level back;
    - attack offsets ±8 ms around the usual 25/50 ms;
    - shorter section phrases with breaths: string legato every ~7 s with a 120 ms gap, woods and horn
      legato every ~8 s with 220 ms.
  - Reference implementation: the music engine `src/music`. Styles `modeled` and `sampled`; numbers in
    `src/music/profiles/*.json`; design in `docs/music-engine.md`.
    - It reproduces La Forja's `expr.mjs` output exactly and only carries B.
    - La Forja's own generator keeps `EXPR_A=1` for the old version.
  - The rejected A (slurs always at 110–120, CC11 sunk to ~20 at the phrase end) must not come back through
    older docs.
  - *Evidence: ear (A/B) · Heard on: La Forja del Alba bars 52–64, 2026-11-02 · Scope: SWAM soloists and
    Albion longs/legato. On other libraries (SSO) the player numbers transfer only through
    [[library-translation-table]].*

## Moved out of this note

These are operating rules or library facts, not taste. Their text lives on where it is used.

- **R10 Session safety** (save early, edit live work surgically, check each build response, load heavy
  plugins one at a time) → `AGENTS.md`, REAPER Safety Rules.
- **R11 An empty Kontakt instance and the owned libraries** → [[library-translation-table]], section "Pitch,
  keyswitch and loading facts the user corrected".
- **R12 Never type into plugin windows during computer use** → `AGENTS.md`, REAPER Safety Rules.
- **R13 Library pitch quirks** (EZbass, Ample Bass J, SWAM, Toontrack drums) → [[library-translation-table]],
  same section.

## Apply

1. Before delivering, play the result back mentally against R1–R6 and the rules whose scope covers the piece.
2. After delivering, ask the user to listen. Record what they validate, with its label: evidence, where it was
   heard, scope.
3. New taste goes into memory, and into this note if it reaches beyond one library.

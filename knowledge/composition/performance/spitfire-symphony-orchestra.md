---
id: performance.spitfire-symphony-orchestra
title: Programming Spitfire Symphony Orchestra (SSO, Kontakt 2024–2025)
aliases: [SSO, Spitfire Symphony Orchestra, Spitfire Symphonic Strings, Symphonic Brass, Symphonic Woodwinds, Performance legato Spitfire, Total Performance, UACC, keyswitches Spitfire, timbales SSO, arpa SSO, harp pedals, glissando arpa, piano SSO]
domain: performance
tags: [spitfire, sso, kontakt, legato, keyswitch, uacc, velocity, vibrato, timpani, harp, piano, library-guide]
style_scope: Spitfire Symphony Orchestra Kontakt library v1.0–1.4.x (relaunch, new UI)
use_when: Writing MIDI (notes, velocity, CC1/CC11/CC21 curves, keyswitches) for any Spitfire Symphony Orchestra patch, or choosing between its Performance, Total Performance and All-techniques patches.
summary: "SSO Performance patches choose the articulation from velocity, overlap and playing speed: overlap = legato; on strings the slur velocity picks portamento (1–19), fingered (20–84) or bowed (85–127), and the first note's velocity picks a smooth (1–9) or short-articulated attack. Total Performance winds and brass read CC21 0–9 as flutter tongue, so never park vibrato at 0. All-techniques patches use latching keyswitches from MIDI 0. Timing and latency are undocumented: measure before setting early starts."
sources: ["SSO user manual (Spitfire, 96 pp., (c) 2026) p.11-19, 26-30, 36, 43-49, 53-59, 61-70, 77-81, 87, 89-95", "SSO What's New 1.0.1 PDF p.6-12", "SSO changelogs 1.0.1, 1.0.2, 1.1, 1.3, 1.3.4 (local Documentation) and 1.4.7 (support.spitfireaudio.com)", "Spitfire support: Total Performance additions (article 11815652)", "Spitfire Symphonic Brass manual v5 p.9, 17", "secondary: Sound On Sound SSO review 2024; Steinberg forum thread 914288"]
related: ["[[_performance]]", "[[library-translation-table]]", "[[user-taste]]", "[[legato-overlap-and-attack-offsets]]", "[[cc-expression-phrase-shapes]]", "[[orchestral-mockup-template]]"]
---

# Programming Spitfire Symphony Orchestra

Status keys: **M** measured in this project, **D** documented (source in brackets), **S** secondary
source, **I** inferred, **A** assumed. Kontakt note names: C-2 = MIDI 0, C-1 = 12, G-1 = 19, C0 = 24, C3 = 60.

## Core idea
- **All / Core / Decorative techniques**: one patch, many articulations, chosen by keyswitch. *All* = Core +
  Decorative (manual App. E).
- **Performance / Total Performance**: no keyswitches. The script picks attack and legato type from
  velocity, overlap and playing speed (manual p.16, 27, 46). They load as *Articulation locked* (What's New
  p.9). Use them for melodic lines.
- **Motif Brass Performance** (Trumpets a3, Horns a4, Trombones a5; added 1.4.7): the patch itself decides
  staccato or marcato, so it depends less on exact velocity. Ensembles only (manual p.48).
- **Curated Ensembles**: pre-voiced stacks (Tutti Long, Brass Choir, Woodwind Orchestrator…) for sketches.

## Controllers (D unless marked)
| Control | MIDI | Meaning |
|---|---|---|
| Dynamics | CC1 | crossfades the recorded dynamic layers. Longs follow CC1; shorts follow velocity unless *CC mapped vel.* is on (p.11, 43-44) |
| Expression | CC11 | trim inside the instrument volume (CC7) (p.11) |
| Vibrato | CC21 | crossfade non → molto vibrato on longs (p.17, 43); zones in Total Performance (below) |
| Release, Tightness, Variation, Bow Emph. | CC unknown | Release = release-trigger amount; Tightness cuts into the start, which is tighter but less real; Variation = rip/fall speed or 2/3/4-tongue multitongue; Bow Emph. = bow-change emphasis in Performance strings (p.11, 28, 46) |

Since v1.1, the Bass Trombones a2 rip/fall speed is on CC1. In Horns a2 and Solo Horn All techniques,
**Tightness above 64 gives staccatissimo** (What's New p.12). *CC mapped vel.* lets the Dynamics CC set
velocity (p.12). The harp pedals use CC40–46 (p.62).

## Performance strings (Violins 1/2, Violas, Celli, Basses, Sul G / Sul C)
(Manual p.16. This is the legacy Symphonic Strings scheme. The 1.3 and 1.4.7 updates tweaked these
patches, so confirm by ear.)
- **First note of a phrase**: velocity 1–9 gives a smooth attack. 10–127 adds 3–4 layers of
  spiccato/staccato attack with 6 RR. SOS (S) describes the same thing differently: low = normal attack,
  medium = staccato, high = marcato start.
- **Overlapped note, slow playing**: velocity 1–19 = portamento, 20–84 = fingered slur, 85–127 = bowed
  (bow change).
- **Overlapped note, faster playing**: 1–84 = fast fingered, 85–127 = fast fingered with a slight accent.
- **Very fast playing**: run transitions (m2, M2, m3); 85–127 accented.
- Playing speed picks the transition set automatically. **No ms thresholds are published.**
- Polyphonic legato voicing was removed from Sul G/C (1.0.1). The Sul G/C patches answer UACC 37 (1.1).

## Total Performance winds and brass (D: support 11815652; SSB manual p.17)
| | Flute Solo TP | Trumpet Solo TP |
|---|---|---|
| CC21 | 0–9 flutter, 10–49 non vib, 50–89 poco, 90–127 molto | 0–9 flutter, 10–64 non, 65–127 molto (older SSB manual: 10–39 non, 40–64 poco) |
| Attack velocity | 1–9 tenuto; 10–120 staccato/staccatissimo (speed picks); 121–127 overblown | 1–9 tenuto; 10–123 staccato/staccatissimo; 124–127 marcato |
| Overlap velocity | 1–84 slurred, 85–127 tongued; runs and m2/M2 trills by speed | same |

- The attack round robin resets after 1.5 s without attacks.
- The Play Guide padlocks lock an attack or interval range. This helps auditioning, not rendering.
- Oboe Principal TP and Tenor Trombone Solo TP (1.1) follow the same scheme; their exact zones aren't
  published.

## Other documented behaviour
- **Fanfare (a6)**: the range is repeated for two hands. Velocity 1–99 = fast staccato, 100–110 = static
  staccato, 111–127 = marcato as a longer final note (p.27).
- **Multitongue**: a hard hit gives an accented last note, a soft hit a snatched one (p.28).
- **Loops**: holding a long beyond a breath exposes the loop. The manual's example is the contrabass
  trombone at ff, about 1.5 s per breath (p.28).
- **Round robins**:
  - *2x RR* layers two takes at −6 dB and is not used on legato;
  - *Neighbouring zones* fakes legato RR across 3 intervals;
  - *Reset from* G-1 (19) on section patches, C0 (24) on Performance, C-1 (12) on harp/piano;
  - *Reset on transport* (p.12, 23, 47).
- **Timed short artic RTs**: shorts end with a release trigger at note-off, so the note length shortens
  them (p.12).
- **Hall trigger**: adds the room tail when the dynamics fall fast (p.12).
- **Keyswitching modes** (p.13):
  - Normal, Articulation locked, Custom KS, UACC (CC32), UACC KS (one key, velocity = UACC value,
    layerable), Program change.
  - 1.3.4 adds switches for *CC32 articulation change* and *polyphonic keyswitches*.
  - Dummy keyswitches mute a patch so two patches can share one MIDI channel (p.78).
- **UACC v2** (p.87):
  - Long: 1 generic, 7 muted, 8 soft/flautando, 9 hard/cuivre, 10 harmonic, 11 trem/flutter,
    16 molto vib, 17 sul tasto/bells up, 18 sul pont.
  - Legato: 20 generic, 26 muted, 31 slow/portamento, 32 fast, 33 run.
  - Short: 40 generic, 42 spiccato, 44 staccato, 50 tenuto, 52 marcato, 56 pizzicato, 57 Bartók,
    58 col legno, 61 harmonic.
  - Decorative: 70–73 trills m2/M2/m3/M3, 75 multitongue. Synced 81/82 = 150/180 bpm. 90–99 FX,
    100 rips, 101 falls.
  - The source table is badly typeset. With UACC on, the UI prints each articulation's value next to its
    name (What's New p.10), so read it there.
- **Mics**: Close, Tree (loads by default), Ambient, Outriggers, and Leader for string sections only.
  Percussion, harp and solo strings have Close/Tree/Ambient; the piano adds Outriggers (p.53, 67, 79). Pulling a fader to 0 unloads that
  mic.
- **Ranges** (p.15, 26, 42; C4 = 60; probably sounding, but the blue keys rule):
  - Strings: Vn G3–C#7, Va C3–F#6, Vc C2–Bb5, Cb C1–F#3.
  - Brass: Tpt Db3–D6, Hn D2–F5, Tbn F1–C5, B.Tbn Eb1–Ab4, Tuba C1–Eb4.
  - Woods: Fl C4–C7, Picc D5–G#7, Ob Bb3–G6, CA E3–Bb5, Cl D3–F6, B.Cl Bb1–F5, Bsn Bb1–D5, Cbsn Bb0–Bb3.
- **Timing**: 1.0.1 moved the start points of all string spiccatos, the Horns a2 staccato and the Bass
  Clarinet staccato. Spitfire's advice: tighten while playing in, then loosen and compensate with a
  negative track delay (p.11). **No delay values are given.**

## Percussion (Kickstart)
- **Controls**:
  - Dynamics crossfades layers.
  - Releases blurs roll and swell tails.
  - Variation changes stick or variant. *Set Variation KS* starts at C-2.
- **Options**: *CC based velocity*, *Roll on high vel.* (timpani only since 1.0.1), RR reset C0
  (p.54-59).
- **Two-finger mapping** spreads rolls, flams and trills over two keys (p.58).
- **Timpani**:
  - 7 dynamic levels (S: SOS).
  - The roll keyswitch is D-2 = MIDI 2 (S: Steinberg forum).
  - Users report the keys sound **an octave below** standard (S). This fits our observed hit zones
    ~47–75 and ~83–112 (M, pitch not verified).

## Harp (D: manual p.61-66)
- **Normale**, **PDLT** (près de la table: drier, nasal), **Slid** (each note as part of a glissando,
  for fast arpeggios and custom glisses) and **Flageolet** (harmonics, G2–C6, quiet by nature) all follow
  velocity.
- **Sustain pedal (CC64)** on Normale: down = laissez vibrer, the notes ring out; up = sons étouffés,
  each note is damped at note-off. Write CC64 down for arpeggios that must ring, or set note lengths to
  the wanted ring time with the pedal up.
- **Bisbigliando** (harp tremolo, unmeasured blur): dynamics on **CC1**, not velocity.
- **FX**: string scrapes, palm hits on the low strings (tension cues).
- **Pedals = CC40–46**, order D, C, B | E, F, G, A; three positions each (flat / natural / sharp). All
  natural = chromatic keyboard. As soon as one pedal is flat or sharp, the black keys go silent and the
  white keys play the pedalled scale: write a gliss as a white-key run and the pedals spell the mode.
  The CC value → position mapping is not published: read it from the UI before automating.
- **Glissandi patch**: keyswitches at the bottom pick one of 6 scales (whole tone, harmonic minor, melodic
  minor, major, pentatonic, diminished). Keys F1–E2 straight full sweeps, F2–E3 swirly full sweeps,
  F3–E4 lowest octave, F4–E5 octave below middle C, F5–E6 octave above, F6–E7 highest octave. The
  scale's root is not documented: check by ear before using it in a key.
- Round-robin reset key C-1 (12).

## Piano (D: manual p.67-70)
- Mics Close, Tree, Ambient, Outriggers.
- **Pedal Volume** sets the level of the pedal noise; **Pedal Dyn** chooses soft / medium / hard pedal
  samples. **Auto pedal vol** (Options, linked to **CC17**) sets the pedal noise from the last key's
  velocity: turn it off if CC17 is written for something else.
- Round-robin reset key C-1 (12).

## Project facts (M)
- All-techniques patches use **latching keyswitches from MIDI 0 in strip order**.
- Violins 1 order: Long, Long CS, Long Harmonics, Long Flautando, Long Sul Pont, Long Sul Tasto,
  Long Sul G, Marcato Attack, Spiccato, … FX.
- This order **differs from manual App. E**, which has no Long Sul Tasto and only 2 trills. Trust the
  loaded patch.
- Horns a6: Long, Long Cuivre, Marcato, Tenuto, Staccato, Multi Tongued, Rip, Fall (= App. E).
- Violins 2 / Violas / Celli: the same strip without Long Sul Tasto (Sul G / Sul C in its place): Long 0,
  Flautando 3, Spiccato 7, Short 0'5 8, Pizzicato 14, Long Super Sul Tasto 18, Tremolo 21 (Flautando on
  Violas and Pizzicato on Basses verified playing, Nov 2026).
- Basses: Long, Long Harmonics, Long Flautando, Long Sul Pont, Marcato Attack, Spiccato, Short 0'5, Short 1'0,
  Staccato Dig, Short Spicc-Pizz, Short Harmonics, Pizzicato (11)… No sul tasto.
- Flutes a2: Long, Long Flutter, Long Harmonics, Long Overblown, Long Hollow, Multi Tongued, Marcato, Tenuto,
  Staccato, Short Overblown. Oboes a2: Long, Long Flutter, Marcato, Staccato, Trills. Clarinets a2: Long, Multi
  Tongued, Marcato, Tenuto, Staccato, Trills. Bassoons a2: Long, Long Flutter, Multi Tongued, Marcato, Tenuto,
  Staccato, Trills.
- Trumpets a2: Long, Long (Muted), Marcato, Tenuto, Staccato, Trill m2, Trill M2, Multi Tongued, Long Mariachi,
  Rip. Tenor Trombones a2: Long, Long Cuivre, Marcato, Tenuto, Staccato, Multi Tongued, FX Glissandi, Rip,
  Fall. Tuba Solo: Long, Long Stopped, Marcato, Tenuto, Staccato, Short Stopped, Rip, Fall.
- A keyswitch only reaches Kontakt if playback starts before it: to check one by ear, play from a bar earlier.
- One section plays one articulation at a time: a long chord and a tremolo (or pizzicato) on the same
  section's patch make the keyswitches flip between simultaneous notes. Give each articulation its own section
  for that passage.
- CC1/CC11/CC21 confirmed on Violins 1.

## Rules
- R1 `MUST` Overlap notes to get legato in Performance/TP patches. A gap re-attacks with the velocity-chosen attack.
- R2 `NEVER` let humanised slur velocities in Performance strings fall below 20: that is portamento. Use 1–19 only on purpose.
- R3 `MUST` Keep CC21 ≥ 10 in Total Performance patches. CC21 0–9 is flutter tongue. Start vibrato ramps at 12, not 0.
- R4 `PREFER` A first-note velocity of 1–9 for soft legato entries in Performance strings. Use ≥ 10 only when an articulated start is wanted.
- R5 `AVOID` Velocities above 120 (flute) or 123 (trumpet) on TP notes unless you want overblown or marcato.
- R6 `PREFER` Write keyswitches as MIDI notes, not UACC, unless the patch is set to UACC. Remember that CC32 changes articulation by default.
- R7 `MUST` Measure attack and legato delay per patch before adding early starts ([[library-translation-table]] R2).

## How to program SSO in our generators
- **Patch choice**:
  - lines → Performance/TP (locked);
  - chords, ostinati, pads → All techniques with keyswitches;
  - one articulation per track is also fine (manual p.77).
- **Keyswitch**:
  - send it 0.05 beat before the first affected note, length 0.1 beat, velocity 100, on the same channel;
  - only when the articulation changes, because keyswitches latch;
  - never two at once, which would layer them.
- **CC1**:
  - same phrase shape as Albion ([[cc-expression-phrase-shapes]]), scaled to SSO after a CC1 → dB
    measurement;
  - start at 40–55 for mp, peak 90–110;
  - lead the note-on by about 120 ms (A).
- **CC11**: a static trim of 100–110 per section; small breath dips only.
- **CC21 vibrato**:
  - strings longs 30–60 at rest, 70–100 on expressive peaks;
  - TP flute 55–85 (poco), 95+ (molto); TP trumpet ≥ 70 for vibrato, 20–50 for straight tone.
- **Velocity on Performance strings**:
  - phrase start 6–9 soft, 40–80 articulated;
  - slurs 40–80 (fingered);
  - re-bow or détaché 90–110;
  - portamento 8–15 only on wide expressive leaps.
- **Velocity on TP winds/brass**: attack 5–9 for a tenuto start, 40–100 for a tongued start; slurs 40–80,
  tongued legato 90–115.
- **Shorts (All techniques)**: velocity = dynamics, 40–110 with sd ≈ 10. Raise Tightness rather than moving
  notes.
- **Overlap**: 30–50 ms, as in R17 ([[legato-overlap-and-attack-offsets]]). Keep it under one beat at fast
  tempos so playing-speed detection still sees a fast passage (I).
- **Anticipation** (A, until measured):
  - legato slurs 100–150 ms early;
  - long attacks 60–100 ms;
  - shorts 0–20 ms.
- **Timpani**: hits by velocity; rolls via the D-2 keyswitch or *Roll on high vel.*, with Dynamics (CC1)
  on the roll. Write the pitch an octave above sounding only after a render confirms it.
- **Rendering**: switch *Reset on transport* on for reproducible RR. Check that *Purge unused* doesn't drop
  first notes in a faster-than-realtime render (I).

## Open questions (measure or A/B by ear)
1. Legato transition delay per section (slow, fast, run, portamento) and long/short attack delay, in ms.
2. Playing-speed thresholds that switch slow → fast → runs, and staccato → staccatissimo.
3. CC1 → dB and CC11 → dB curves for strings, brass and woods longs; velocity → dB on spiccato and staccato.
4. Does a TP staccato attack still sustain when the note is held? Does strings velocity ≥ 10 overlay a
   short attack on a held note?
5. Timpani: key → pitch, the zone of each articulation (Muted, Roll, Roll Muted, Swell mf/F), and the
   keyswitch for each.
6. The meaning and CC of: Trillable legato, Legato chord mode, Vel. legato voicing, Bridge repeats, Two
   handed, Humanised tuning, Trem on max vel. None of these are documented.
7. The CC numbers of Release, Tightness and Bow Emph., and whether Release defaults to CC17.
8. Whether 1.4.7 changed the strings Performance velocity zones.

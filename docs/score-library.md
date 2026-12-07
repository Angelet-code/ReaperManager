# Score library

A local corpus of real scores in symbolic form (MusicXML) and of single orchestral players recorded without a
room, indexed so that a writing session can look up how composers actually solved a situation — who carries
the melody, who doubles it and at which octave, how many players a written `ff` really uses — without loading
the corpus into context.

**Status (6 Dec 2026): measured, not validated by ear.** Everything below is evidence from scores and
recordings. It does not override `knowledge/composition/workflows/user-taste.md`, a locked passage or the
user's ear, and none of it is in the knowledge vault. Offer what it suggests as a take or an A/B.

## Where things are

| Path | What | In git |
| --- | --- | --- |
| `scripts/score-library/` | reader, analyser, catalogue builder, search, statistics, anechoic measurement, patch-against-player comparison | yes |
| `reference-scores/raw/` | the downloaded corpora (4.6 GB) | no |
| `reference-scores/catalog/` | `movements.jsonl`, `passages.jsonl`, `features/<id>.json`, `stats.json` (33 MB, rebuilt in under a minute) | no |
| `reference-audio/anechoic/` | Aalto anechoic orchestra and PHENICX-Anechoic annotations (2.5 GB), `analysis/beethoven7_notes.json` | no |

| Corpus (`--corpus`) | Content | Scores | Trust |
| --- | --- | --- | --- |
| `openscore-orchestra` | Bach, Haydn, Schubert, Beethoven (9 symphonies), Brahms (4 symphonies), Bruckner 5, Beach, L. Boulanger; one file per movement; main-melody annotation bar by bar | 95 | proof-read edition; the reader agrees with the corpus tables on 99.75 % of 3.48 M cells |
| `openscore-string-quartets` | 63 composers (Haydn 38, Mozart 23, Dvořák 18, Beethoven 12, Mayer 9, Schubert 8…); one file per quartet or movement | 196 | proof-read edition |
| `pdmx` | screened user uploads: Wagner (30), Mozart (42), Tchaikovsky, Dvořák, Ravel, Mahler, Rimsky-Korsakov, Saint-Saëns, Prokofiev, Shostakovich, Vivaldi, Corelli… | 216 | nobody proof-read them; kept as separate groups in the statistics |

507 scores, 195,855 bars, 4.04 M notes, 32,377 passage cards.

PDMX offers 254,077 files; 979 are ensemble scores by concert composers that are not arrangements, and 216
survive the check made after reading each one (orchestral or string-orchestra forces, dynamics on at least 60 %
of the notes, not a repeated upload, not a movement OpenScore already has). `raw/pdmx/rejected.json` gives the
reason for every other one. Pop, band and game-music transcriptions were left out on purpose: their
orchestration is the uploader's.

## Using it while writing

1. Describe the situation as filters and search. Each result is one line: forces, dynamic, melody carrier,
   doublers, bass.
2. Print two or three of the passages as a reduction and read them. That is the whole budget: do not open
   `passages.jsonl`, `stats.json` or `features/*.json` directly.
3. For a number rather than an example, ask the statistics for one table of one group.

```powershell
python -I scripts/score-library/query.py find --melody hn --dyn loud --has tbn,tba --limit 8
python -I scripts/score-library/query.py find --corpus pdmx --composer wagner --tag tutti --dyn ff --min-bars 4
python -I scripts/score-library/query.py find --corpus quartets --tag pizz --melody vc
python -I scripts/score-library/query.py show orch-brahms-op-98-4#19
python -I scripts/score-library/query.py show orch-brahms-op-98-4 --bars 1-8 --parts fl,hn,tbn
python -I scripts/score-library/stats.py --group romantic --table doubling
```

Instrument codes: `picc fl ob eh cl bcl bn cbn hn tpt tbn tba timp perc harp kbd vn1 vn2 va vc cb sop alt ten
bass`. `--dyn` takes a class (`soft` = up to p, `mid` = mp–mf, `loud` = f and above) or marks (`pp,ff`).
Tags: `tutti strings-only winds-only brass-only winds+brass solo unison pizz tremolo`. `--doubler` is a code
plus the offset in semitones (`fl+12`, `vn2-12`, `ob=` for unison). `--melody` and `--doubler` only work on
`openscore-orchestra`, the one corpus with a melody annotation. Statistics groups: `baroque`, `classical`,
`romantic`, `orchestra`, `quartets`, `pdmx-baroque`, `pdmx-classical`, `pdmx-romantic`, `pdmx-late`, or any
composer name; tables: `tessitura presence doubling melody chords spacing pairs outer`.

A passage is a stretch where the playing forces and the dynamic class stay put (cut at rehearsal and tempo
marks, double bars, and after 16 bars). In a reduction, `[ff]` is a new dynamic, `:2` a duration in quarters,
`~` a note held from the bar before, `.` staccato, `>` accent, `_` under a slur, `z` tremolo strokes, `p`
pizzicato.

## What the scores say

Shares of written sounding time. "Classical" is Haydn, Schubert and Beethoven (39 movements), "romantic" is
Brahms, Bruckner, Beach and Boulanger (26). The PDMX groups move in the same direction on every point below,
with weaker numbers (those uploads often put two players on one staff).

**Loudness is written with the number of players, not only with the mark.**

| Written | Classical: parts sounding | Romantic: parts sounding | Total span |
| --- | --- | --- | --- |
| pp | 6.5 | 7.2 | 29–30 st |
| p | 7.1 | 8.4 | 30–33 st |
| f | 12.8 | 12.8 | 40 st |
| ff | 14.0 | 16.0 | 41–43 st |
| fff | 15.8 | 19.3 | 44–46 st |

- Trumpets play in 5 % of the classical `p` time and 59 % of the `ff` time; timpani 6 % → 44 %. Romantic:
  trumpets 10 % at p, 33 % at f, 58 % at ff, 81 % at fff; trombones 10 → 23 → 53 → 77 %; tuba 6 → 24 → 41 → 70 %.
- Flutes 38 % → 78 %, horns 39–50 % → 72–78 %, double basses 46–53 % → 83–85 %. Horns are the brass that is
  already there in soft music.

**Doubling.**

- Double bass: the cellos play the same line an octave above for 90 % (classical) / 79 % (romantic) of it.
  Cello and bassoon in unison 27–28 %. Contrabassoon with the basses in unison 85 %. Tuba with a trombone an
  octave above 81 %.
- Flute: an oboe an octave below about 52 %, a clarinet an octave below 40–55 %, a bassoon two octaves below
  24–36 %. Piccolo with the flute an octave below 68 % (classical).
- Trumpet with a horn an octave below 35–40 %. First violins with the seconds an octave below 21–26 %.
- Second player of a pair: flutes in unison 36 % / thirds 29 % (classical), unison 49 % (romantic); oboes
  and clarinets mostly in thirds (36–37 %); bassoons thirds 35 %, unison 27 %, octave 23 %; horns in octaves
  51 % (classical) but octave 36 / unison 25 / thirds 20 % (romantic); trumpets in octaves 67 % → 47 %.
- Two different woodwind pairs are stacked, not interleaved: clarinets over bassoons 86–90 %, oboes over
  bassoons 98 %, flutes over clarinets 81–84 %, flutes over oboes 63–68 %. The exception is oboes with
  clarinets, interlocked and sharing notes 36 % of the time in the romantic scores.

**Melody** (the corpus annotation names one carrying part per bar, the top one when several double).

- Carrier: first violins 43 % / 37 %, flute 20 % / 22 %, oboe 10 % / 9 %, clarinet 5 % / 7 %; in the romantic
  scores also horn 8 % and trumpet 4 %.
- A soft melody is alone 51–54 % of the time (0.8 doublers on average). A loud one has 2.5 (classical) / 2.0
  (romantic) doublers.
- Loud first violins: seconds an octave below 28–39 %, flute in unison 14–19 %, oboe in unison 17 %. Loud
  flute: oboe an octave below about 60 %, clarinet an octave below 47–61 %, bassoon two octaves below about
  40 %. Loud horn (romantic): another horn in unison 75 %.
- The melody carries the same written dynamic as the accompaniment 87 % (classical) / 73 % (romantic; one
  level louder 12 %). It is made to speak by register and by thinning: the nearest accompaniment note sits a
  median 5 semitones away above and 5–6 below, and the accompaniment has 5–6 parts under a soft melody,
  10–11.5 under a loud one.

**Chords and spacing.**

- On major triads, counted per instrument: root 41–42 %, fifth 30 %, third 29 %. Classical brass avoid the
  third (root 47 / fifth 32 / third 16 %); romantic brass take it (37 / 30 / 25 %). The bass note is the root
  60–62 % of the time and the third 19–22 %.
- String quartets double the third in only 20 % of root-position triads and 27.5 % of first inversions.
- Gap between neighbouring sounding pitches: below C2 it is an octave or more 93–95 % of the time; C2–B2
  median an octave; C3–B3 median a fourth; from C4 up median a major third (thirds 41–45 %).
- Cellos and basses an octave apart 89 % / 78 % of their shared time. First and second violins a median 8 / 6
  semitones apart (octave 27–30 %, unison 14–17 %). Violas and cellos a median 10 / 12.
- Lowest voice: double basses 53 % / 45 %, bassoon 14–16 %. Highest: flute 46 % / 40 %, first violins
  24–26 %, oboe 11–13 %. Everyone in octaves or unison 8 % / 6 % of the time.

**Where each instrument spends its time** (sounding pitch, both periods together; the 5–95 % band is the
working register, not the range).

| Code | 5 % | Median | 95 % | Median soft → loud |
| --- | --- | --- | --- | --- |
| picc | C6 | A6 | G7 | G6 → Ab6 |
| fl | B4 | C6 | G6 | B5 → C6 |
| ob | F#4 | E5 | B5 | Eb5 → E5 |
| cl | C4 | Bb4 | Ab5 | A4 → B4 |
| bn | F2 | Ab3 | F4 | A3 → Ab3 |
| cbn | E1 | D2 | D3 | Bb1 → D2 |
| hn | Bb2 | D4 | Bb4 | C4 → D4 |
| tpt | A3 | Bb4 | G5 | A4 → Bb4 |
| tbn | A2 | B3 | A4 | Ab3 → B3 |
| tba | Bb1 | F#2 | F3 | F#2 → F#2 |
| timp | F2 | B2 | E3 | Bb2 → C3 |
| vn1 | C#4 | Eb5 | E6 | C5 → F5 |
| vn2 | A3 | Ab4 | A5 | F4 → A4 |
| va | Eb3 | C#4 | C5 | B3 → D4 |
| vc | E2 | Eb3 | E4 | C#3 → Eb3 |
| cb | F1 | D2 | D3 | C2 → Eb2 |

## What real players do (anechoic recordings)

Beethoven, Symphony 7, first movement, bars 1–53: one player per instrument recorded alone in an anechoic
room, all at the same gain, so level differences between tracks are real. Every note is labelled from the
score (written dynamic, slur, staccato) through the hand-made PHENICX alignment: 3,483 of 3,770 written notes
(regenerated 7 Dec 2026; the viola's tremolo strokes now count as their repeats). That alignment gives the
wrong score position to some notes (two notes at one position, the rest of the bar a sixteenth early); its
order and its times are right, and `timed_events` matches such runs by order. Each note in the JSON says how
it was matched (`src`: `position` 3,451, `order` 32) and whether the end of its window came from an
interpolated neighbour (`next_interpolated`, 179). The 287 notes not measured are counted per track and reason
under `skipped` (279 with no annotation row, 6 with too short a window, 2 not sounding).
`python -I scripts/score-library/anechoic_measure.py --summary` prints every table.

**Level of one player** (frontal microphone at about 2 m, dB relative to one violin at the same written
dynamic).

| | Flute | Oboe | Clarinet | Bassoon | Horn | Trumpet | Viola | Cello | Double bass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| at p | +8 | +6 | +7 | +9 | +16 | – | +1 | +6 | +11 |
| at ff | +7 | +5 | +8 | +4 | +15 | +20 | +5 (2 notes) | +12 | +7 |

- A section of 14 violins is about 11.5 dB above one violin: roughly one flute or clarinet plus 4 dB, one horn
  minus 4 dB, one trumpet minus 8 dB.
- From written p to written ff one player gains only 7–8.5 dB (flute 7.5, oboe 6.7, clarinet 8.5, horn 6.7,
  violin 8.2; bassoon 3.4; the viola's 12.0 rests on 2 ff notes). Written pp and p are the same level on the strings (−63.1 and −63.3).
  The rest of an orchestral crescendo is the added players in the table further up, and brightness: the
  spectral centroid rises by 1.28 on the flute, 1.34 on the clarinet, 1.15 on the violin and 1.11 on the horn
  between soft and loud notes.

**Start and end of a note.**

- Attack from −20 dB to −3 dB of the note's level: oboe 15 ms, flute, clarinet and bassoon 25, horn and
  trumpet 30, violin 35, cello and viola 45, double bass 50. It does not change between soft and loud notes.
- After the player lets go, the instrument alone falls 20 dB in: flute 70 ms, clarinet and oboe 100, trumpet
  120, bassoon 130, viola 155, violin 170, horn 320, cello and double bass 450.

**How long a written note is held** (share of the written value with the level within 6 dB of the note).

| | Winds and brass | Violin, viola | Cello, double bass |
| --- | --- | --- | --- |
| Slurred, a quarter or longer | 0.86–0.99 | 0.94–0.98 | – |
| Unslurred long note | 0.65–0.91 (oboe 0.65, horn 0.78, flute 0.85, bassoon 0.91) | 0.86–0.95 | – |
| Unslurred quarter | 0.70–0.97 | 0.65–0.67 | 0.64–0.82 |
| Sixteenths at 0.22 s, tongued or bowed | 0.32–0.59 | 0.52–0.66 | 0.61–0.86 |
| Staccato quarter | 0.32–0.50 | – | 0.63–0.87 |

- Between two tongued wind notes the level drops 22–35 dB (brass 40–49): there is silence. Between two bowed
  notes it drops 22 dB on the violin, 17 on the viola, 13 on the cello and 8–10 on the double bass: low
  strings never stop sounding, and their sixteenths stay audible for the whole written value.
- Under a slur the dip is 5–9 dB (horn 12).

**Vibrato and shape.**

- Vibrato on notes of 0.4 s or more: oboe 84 % of them (±15 cents, 5.0 Hz), violin 75 % (±20 cents, 5.9 Hz,
  reaching its width about 0.2 s in), flute 53 % (±12 cents, 4.5 Hz, about 0.25 s in), viola 46 % (±16 cents,
  5.7 Hz), bassoon 28 %, clarinet and horn none.
- A held wind note peaks in its first quarter and loses about 4 dB by the end; brass peak at 15 % and lose
  8 dB; the violin swells — 5 dB down at the start, peak at 40 % of the note, 7 dB down at the end — and the
  viola peaks earlier (30 %) and falls further (11 dB down at the end, 64 notes);
  the flute stays flat within 2 dB.
- The players sit 3–14 cents above A = 440 (flute and trumpet about +25).

## One of our patches against its player (SSO solo flute)

The first-flute part of the same excerpt (181 notes, 179 measured), played by `SSO - Flute Solo - Total
Performance` at the flautist's own onset times and measured with the same code. Takes on one track:

- `escrito`, the page read plainly: velocity 80, lengths 0.9 of the value (0.8 repeated notes, 0.5 staccato),
  slurs overlapped, one dynamics value (CC1) per mark (pp 30, p 45, mf 70, f 95, ff 115), vibrato (CC21) at 64.
- `medido`, the first recipe further down: lengths and lead times from the player, controllers in steps.
- `fraseo`, the notes of `medido` with the controllers as lines and every held note placed from a level table
  of the patch (further down). Heard by the user on 6 Dec 2026: "Hemos vuelto a mejorar", but its repeated
  sixteenths (C6, bar 30) "no suenan limpias".
- `fraseo 2`, `fraseo` with the 56 short notes that sit next to the same pitch at velocity 110 instead of 127
  (bars 14, 30–31 and 43–48; nothing else differs). The user, 6 Dec 2026: "Mejor", and then: "en la
  referencia, se escucha claramente la dinámica subir, no noto tan clara la dinámica en sso".
- `fraseo 3`, `fraseo 2` with the hairpins redone (further down): each one starts at its own first note and
  rises in a straight line in dB, and its short notes follow the patch's own law for short notes. 96 notes get
  another CC1 value (bars 9, 14–15, 21–22, 30–31, 37–38, 45–48). The user, 7 Dec 2026, on its vibrato lane:
  "Estás dejando el vibrato arriba casi todo el rato. ¿Eso tiene sentido en una flauta? Yo creo que no.
  Además, que estés utilizando el vibrato de manera binaria no tiene sentido." Nothing said on its crescendos.
- `fraseo 3b`, `fraseo 3` with 10 loud held notes (E6 and E5 at f and ff) moved to the brighter recording.
  Beside it for the ear to choose; not heard yet.
- `fraseo 4`, `fraseo 3` with the vibrato redone (further down): each held note on the recording whose
  vibrato is nearest to the flautist's on that same note, the one without vibrato included, and the short
  notes on the band without vibrato. Notes, lengths and velocities are those of `fraseo 3`. Active since
  7 Dec 2026; not heard yet.
- `puerta`, `medido` with the tongued long notes started behind closed expression (further down). Rejected by
  ear and taken out of the project; `gen6/puerta.json` rebuilds it.

**Measure on the close microphone.** The patch loads with one microphone sounding, the Decca tree in the hall
(Kontakt parameter `Mic 2 level`). `Mic 1 level` is the close spot (mono, about 7 dB louder), `Mic 3 level` the
ambient pair, `Mic 4 level` the outriggers; setting a level through `set_fx_param` turns that microphone on.
Everything below was measured on the close microphone alone, and the lab track plays through it. The tree alone
had given, for the same `medido` take:

| | Flautist | Tree | Close |
| --- | --- | --- | --- |
| Attack −20 to −3 dB (ms) | 25 | 68 | 20 |
| Held share of a tongued sixteenth | 0.45–0.49 | 0.68–0.83 | 0.36–0.44 |
| Dip between two tongued notes (dB) | 34.5 | 11 | 21 |
| Gap between repeated sixteenths, single-pitch test (dB) | 33–44 | 16–17 | 27–30 |
| Peak of repeated sixteenths, note to note (± dB) | 1–3 | 6.5–8 | 2–3.6 |
| Share of the time on the note in a fast run | – | 0.4–0.5 | 0.86–0.9 |

On the tree 3–5 notes of a 15-note fast run cannot be read at all. Two earlier findings were the hall and are
withdrawn: "a tongued note cannot sound shorter than 105 ms" and "the attack is 68 ms".

| | Flautist | `escrito` | `medido` | `puerta` |
| --- | --- | --- | --- | --- |
| p-to-ff range against the flautist's, same notes (dB) | 0 | +2.9 | −1.1 | −1.5 |
| Spread of the notes inside one written p (q75 − q25, dB) | 9.9 | 4.7 | 5.6 | 7.1 |
| Brightness, loud over soft | 1.26 | 1.37 | 1.42 | 1.46 |
| Attack −20 to −3 dB (ms; notes it could be read on) | 25 (154) | 90 (37) | 20 (99) | 20 (102) |
| Note within 6 dB of its level, tongued long notes (ms late; spread) | 0 | +25 (175) | +5 (30–92) | −5 (30) |
| Same, tongued short notes | 0 | +10 (28) | +5 (10) | 0 (10) |
| Same, slurred notes (4–6 notes) | 0 | +210 | +2 (61) | 0 (59) |
| Tongued long notes that drop 6 dB or more under their level after first reaching it (%) | 5 | 68 | 65–68 | 2 |
| Tongued long note stays within 6 dB from (ms after the onset) | 14 | 123 | 97 | 8 |
| Held-note level a tenth of the way in (dB below its peak) | −4.2 | −8.1 | −8.7 | −3.5 |
| Held share, staccato sixteenth | 0.45 | 0.59 | 0.36 | 0.40 |
| Held share, repeated sixteenth | 0.45 | 0.82 | 0.36 | 0.35 |
| Held share, plain sixteenth | 0.49 | 0.89 | 0.44 | 0.48 |
| Held share, staccato eighth | 0.32 | 0.82 | 0.22 | 0.20 |
| Held share, slurred eighth | 0.59 | 1.26 | 0.79 | 0.81 |
| Held share, unslurred long note | 0.85 | 0.94 | 0.88 | 0.86 |
| Dip at a slurred join (dB) | 7.8 | 2.1 | 3.7 | 3.2 |
| Dip at a tongued join (dB) | 34.5 | 11.4 | 21.3 | 22.1 |
| Long notes with vibrato (%) | 59 | 63 | 85 | 82 |
| Vibrato width (± cents) | 14.8 | 12.0 | 18.3 | 16.9 |
| Vibrato rate (Hz) | 4.59 | 5.18 | 5.18 | 5.18 |
| Vibrato at its width after (s) | 0.31 | 0.04 | 0.04 | 0.07 |
| Tuning (cents above A = 440) | +28 | +5 | +4 | +3 |

The spread of `medido` on tongued long notes was 92 ms on one render and 30 on the next with one note changed,
most likely because the short samples rotate between renders. The three rows under it did not move.

**A held note starts in two stages.** Whatever the velocity (10 to 127), the vibrato zone, the dynamics value or
the microphone, a held note is a short sample that sounds 30 ms after the key goes down and lasts 30–50 ms, a
hole 8–16 dB under the note around 100 ms, and the sustain from about 130 ms. Two thirds of the tongued long
notes of the excerpt show it; the flautist is at level in 15–25 ms and stays there. Heard as a start that
stumbles.

**Short notes.**

- A tongued note sounds as a short sample when it is sent up to about 110 ms long. From velocity 64 to 126
  that is one of eight samples per pitch that rotate, the same eight at every velocity in that range: within
  6 dB of the peak for 28–35 ms and within 12 dB for 47–55 ms, with overtones, 27–30 dB down when the next
  sixteenth comes (215 ms). From one note to the next they start up to 17 ms apart and, on C6, differ by 30
  cents.
- The eight are not level. About the median of the set: E5 has two weak ones (−6, −7 dB) and a strong one
  (+4); A5 a strong one (+5.5); C6 a weak one (−3.5); D6 one 10 dB down; E6 two 9–10 dB down. The counter is
  not reset between playbacks or renders and no control steers it, so the weak sample falls on a different
  note each time (`rotacion/`).
- Under velocity 64 the velocity scales the level (C6 at CC1 57, peak in dB FS: 20: −47.0, 30: −44.8,
  40: −41.2, 48: −39.7, 56: −37.2, 64: −34.6; 110: −33.9). Velocity 40 is a softer set (within 12 dB for
  87–107 ms, 20 dB down before the next note, starts up to 52 ms apart). Not used in any take.
- CC1 sets the level of a short note by a law of its own, the same on G♯4, A5, C6 and D6 and on both vibrato
  recordings (`short-gen`, `short-measure`; `cortas/`, `cortas_bajo/`). Peak about the peak at CC1 57 (dB):
  1: −25.5, 14: −16.0, 26: −12.3, 29: −11.6, 30: −7.4, 32: −6.0, 35: −4.2, 42: −3.0, 49: −1.4, 56: −0.1,
  70: +1.8, 84: +3.2, 98: +4.9, 112: +5.9, 127: +6.8. Between 29 and 30 it jumps 4 dB. Peak at CC1 57 in dB
  FS: G♯4 −41.4, E5 −40.6, A5 −38.9, C6 −35.5 (mild recording) and −33.6 (full), D6 −30.3. At one CC1 value a
  short note peaks about where a held note sits.
- Velocity 127 exactly is another sample, the same on every note: within 6 dB for 53 ms and within 12 dB for
  105 ms, 23 dB down when the next sixteenth comes, peaks within 1.2 dB, starts within 5–8 ms. Its spectrum is
  the fundamental with a burst of breath and no overtones (harmonics 2–8 hold under 1 % of the energy, against
  5–8 % for the samples below 127). On one repeated pitch it reads as the even one, and the user heard it as
  not clean (take `fraseo`, bar 30, 6 Dec 2026). On changing pitches it drops notes (some come out 15 dB
  down), and on repeated D6 too (sixteenths at −44 dB FS in `fraseo`); 110 is the velocity of every tongued
  short note since `fraseo 2`.
- Nothing lengthens or tightens a short note. Sent length from 60 to 110 ms changes nothing; at 120 ms the
  sustain arrives on some notes and not on others (35 to 123 ms within 6 dB); from 130 ms at 215 ms apart the
  notes run together. CC1 moves the peak (the law above) and leaves length and spectrum as they are; the
  vibrato recording (CC21) moves it 1–2 dB.
- No release control: CC17 (Release in Spitfire's controller chart) from 0 to 127 changes neither the short
  notes nor the end of a held note, and Kontakt exposes no release or tightness parameter for this patch. A
  held note after the key goes up: 2 dB up for 100 ms (the release sample), 8 dB down at 200 ms, 31 dB down
  at 400 ms.
- The flautist's sixteenths stay within 6 dB of their peak for 82–95 ms, flat, with harmonics up to the
  eighth; between two of them the level falls 53–61 dB; they start within 2.5–6 ms and their peaks follow the
  phrase (0.6–0.8 dB from one to the next). No setting of the patch gives that note.
- His short notes peak 6–14 dB over the held notes of the same passage (bars 21–22, 30–31, 37–38, 44–48); in
  the takes they come −2 to +5.5 dB over (+5 at pp and level at p, from the values of the marks). Not
  corrected in any take.

**Tongued or slurred is decided by the gap between keys.** With 60 ms or more between one key going up and the
next going down the note is tongued (it speaks 36 ms after the key); with less the patch plays its slur,
whatever the velocity: the pitch arrives about 80 ms after the key, and a long note caught this way sits under
its level for half a second (how far depends on the vibrato recording: see the level table).

**Fast notes** (`patch_lab.py speed`: a scale up a ninth and back from C5, and C6 repeated; f unless said).

| Spacing | Tongued scale | Slurred scale | Repeated pitch |
| --- | --- | --- | --- |
| 215 ms (the excerpt's sixteenths) | all notes, sent 90 ms | all notes, pitch 80 ms late ± 29 | gap 23 dB, even, no overtones (velocity 127) or gap 27–30 dB, uneven, with overtones (velocity 110) |
| 150 ms | all notes, sent 60 ms | all notes | – |
| 107 ms (twice as fast) | all notes, sent 40 ms: the limit | all notes, 76 ms late ± 8, the most even | gap 23 dB but uneven (velocity 110, ±17 ms, ±5 dB) or even but blurred (velocity 127, gap 10 dB) |
| 90 ms | uneven even when sent 30 ms | all notes | gap 11 dB (velocity 127) |
| 75 ms | plays as a slur | all notes, on the note 0.89 of the time, dip 7 dB | – |
| 60 ms (16.7 notes a second) | plays as a slur | all notes, on the note 0.84 of the time, dip 6 dB | – |

- A slurred run is sent overlapped by 30 ms at velocity 100, the first note at 110. The pitch arrives 75–80 ms
  after each key at every speed: the whole run goes that much early.
- At pp a slurred run at 107–215 ms per note is untidy (13 of 16 notes read, on the note 0.57 of the time, slow
  slides in the low octave); at 75–90 ms it is clean (0.86).
- Tongued runs faster than 107 ms per note do not exist in this patch; the slur is what it has.

**Dynamics, vibrato, expression** (single-pitch tests on A5 and E6 through the tree microphone; for the level
of a note on the close microphone the level table further down replaces the first two points).

- On the vibrato samples (CC21 at 50 or more) CC1 raises the level without a break: 24 → −55 dB, 48 → −50,
  60 → −47, 72 → −45.5, 100 → −40, 124 → −38. Seventeen decibels, against the flautist's 9 from p to ff, and
  hardly any brightening (centroid ×1.1).
- That curve is one pitch's. The sustain level differs from one sample zone to the next (pairs a whole tone
  apart) by up to 9 dB on the close microphone, differently in each dynamics layer and vibrato zone. A scale at
  one CC1 value is not level.
- The samples without vibrato (CC21 at 25) are three layers that do not line up: −45 dB at CC1 20 up to −39 at
  48, back to −41 at 56 and up to −38 at 84, back to −44 at 86 and up to −40 at 127. Moving CC1 through 51–81
  inside a held note opens a hole of 10–20 dB. At p and mf they are 7 dB louder than the vibrato samples.
- The sustain comes in slowly unless the velocity is high. At CC1 90 a held note reaches −3 dB in 550 ms at
  velocity 50 or less, 190 ms at 80 and 70 ms at 110 or more; at CC1 40, 670 ms up to velocity 80, 440 at 110
  and 220 at 127.
- Vibrato: none at CC21 25, ±7–9 cents at 50–75, ±12.7 cents from 100, at 5.2–5.8 Hz and present from the
  first instant. (Read through the tree; the bands of the control and what a move inside a note does on the
  close microphone are in "The vibrato control" further down.)
- CC11: 110 → −1.7 dB, 90 → −4.8, 50 → −7.7, 30 → −14.6, 10 → −21.5, 0 → silence. Opening it from 0 takes
  8–17 ms.

**The recipe of `medido`.**

- Velocity 110 on tongued notes, 127 on a short note next to another of the same pitch, 45 on a note slurred
  into.
- Note-on 15 ms before the wanted onset, 25 ms on a note slurred into.
- Anything the flautist drives for less than 0.2 s (sixteenths, staccato eighths) is sent 90 ms long. A long
  note ends 30 ms before the end of what he drives; under a slur the notes overlap 60 ms. A repeated pitch
  never overlaps. Before a tongued note on another pitch the key comes up 65 ms early.
- CC1 by mark: pp 46, p 57, mp 64, mf 72, f 104, ff 124, set 30 ms before each note; a straight line in time
  between marks through a hairpin; fp is f, then p a quarter of a second in.
- CC21 at 50 on every note; on a long note the flautist plays with vibrato it goes to 110 a quarter of a
  second after the onset. CC11 stays at 127.

**The level table: what dynamics and vibrato really do** (`patch_lab.py dyn-table`: close microphone, the 12
pitches the excerpt holds, E5 to A6, each tongued for 1.2 s at velocity 110 with the controllers still, and its
13 slurred pairs). The user on `medido`, 6 Dec 2026: "todavía el midi parece que tiene bastantes cosas
abruptas. Siguen habiendo cosas que no suenan naturales". Its controller lanes were square steps, 5 dynamics
steps and 28 vibrato steps of 8 units or more inside sounding notes, and the table says what those did:

- CC1 fades between two recorded layers. One sounds alone from 42 to 84: the same recording, louder as the
  value rises (0.4–0.6 dB a step up to 56, 0.1 dB a step above). The other sounds alone from 91 to 126 (0.1 dB
  a step). Under 35 some pitches get louder again.
- Every sample has a level of its own. At one value the pitches lie 8–15 dB apart. On the mild-vibrato
  recording the loud layer is 6–10 dB *softer* than the soft one on A5–C6, E6 and G6, and 5 dB louder on
  F6–F#6: `medido` had pp over p and f 1.5 dB over p.
- CC21 is not a depth control. It selects one of three recordings by bands (see "The vibrato control"), and
  on one pitch the full one is anywhere from 10 dB softer to 7 dB louder than the mild one. Moved across a
  border inside a note it starts the other recording from its beginning: a hole of 3–10 dB.
- A6 on the full recording in the loud layer (CC1 91 or more): the sample ends 0.7 s into the note, silence
  after it. The mild recording holds it for 8 s.
- A note slurred into: neither the velocity (20 to 127) nor the overlap (20 to 250 ms) changes how it comes
  in. The recording does. On the mild one in the soft layer it sits 10–22 dB under its level between 0.15 and
  0.6 s and arrives after 0.7 s; on the full one 1–9 dB (C6 to A5: 13–16). The flautist is at level in 0.2 s.
- A real flute is uneven too. At one mark the flautist's E5 is 11 dB under his A5 (the patch's: 10) and his
  held notes spread 16–23 dB across pitches. What he does not have is a pitch that changes level with the
  vibrato, or a louder mark that comes out softer.
- Calibrate with the controllers still. A CC1 ramp inside one long note found the same two layers, but it
  mixes the sample's own time shape into the level and cannot tell a sample that ends from a value at which the
  note is silent: it read A6 as silent above 92.

**The recipe of `fraseo`** (`plan_phrase` and `phrased_cc` in `patch_lab.py`). Notes, lengths, lead times and
tongued velocities are those of `medido` (in `fraseo 2` the repeated short notes differ, in `fraseo 3` the
hairpins: see their sections).

- The controllers are lines (`cc_shape` linear). A value holds through the whole note and changes in the gap
  before the next one, or over the 100 ms of a slurred join; inside a hairpin a note carries a line between two
  values. Outside tapers and slurred joins nothing moves 8 units under a sounding note.
- Each held note (driven 0.2 s or more) gets a recording and a CC1 value from the table so that it lands on
  its level: the pitch's own level (the mean of its two recordings at the value of p) plus the flautist's step
  for the mark (pp −6.5 dB, p 0, f +5.8, ff +8.0), on the soft layer for pp to mf and on the loud one for f
  and ff. The patch's balance between pitches is kept.
- One recording per held note, in place before the key goes down. Rule: full for f and ff and where he holds
  a note with vibrato, mild elsewhere. The other one is taken when it lands 2 dB closer, when the rule's
  sample ends (A6), or when it leaves a smaller hole after a slur; a note that slurs into the next takes the
  next one's. Outcome: 58 of the 64 held notes on the full recording, so the vibrato lane hardly moves. His
  own vibrato is widest at p (16.9 against 9.9 at ff). This rule holds up to `fraseo 3`; it put vibrato where
  he has none and `fraseo 4` replaces it (see its section).
- fp is played as p: his fp notes have no loud start and no drop.
- A note he lets die away (25 dB down, 0.25 s or more after he stops driving it, read on his audio: 6 notes)
  keeps the key down as long as he sounds while CC1 falls to 28, 35 or 42, the lowest value the pitch reaches
  getting softer all the way.
- Short notes keep the CC1 value of their mark (inside a hairpin, from `fraseo 3`: see its section). Slurred
  notes go at velocity 56–62; it changes nothing that was measured.
- The first note is the one he plays, A5 (fundamental at 892 Hz); the edition has A6 (`AS_PLAYED`, found by
  `anechoic_check.py --audio`). `escrito` and `medido` in the project still have A6.

Both takes rendered at the same fader:

| | Flautist | `medido` | `fraseo` |
| --- | --- | --- | --- |
| Largest level move within 100 ms inside a held note, median (dB) | 2.9 | 4.8 | 2.4 |
| Held notes with such a move of 6 dB or more (%) | 18 | 18 | 13 |
| Held notes about p: pp / fp / f / ff (dB) | −5.8 / −3.3 / +5.0 / +6.0 | +1.6 / +3.5 / +1.5 / +7.3 | −7.4 / +0.6 / +5.2 / +7.0 |
| One pitch at one mark, largest spread (dB) | 15.0 | 6.8 | 2.3 |
| Held-note levels against his, note by note (r; median difference, dB) | – | 0.53; 4.4 | 0.69; 3.2 |
| Notes slurred into that come in 6 dB or more under his step at the join (of 18) | 0 | 8 | 7 |
| End of the six tapers, 50 ms before he stops sounding (dB about the note) | −7 to −19 | −14 to −61 | −8 to −16 |
| Rendered level against the table, 39 held notes (median; worst, dB) | – | – | 0.0; 1.8 |

**`fraseo 2`: the repeated short notes.** In `fraseo` a short note next to the same pitch went at velocity 127
(the rule of `medido`); in `fraseo 2` it goes at 110 like every other tongued note (`REP_VEL` in
`patch_lab.py`; `passage` now writes this version as `fraseo.json`). Same fader, the 56 notes that changed:

| | Flautist | `fraseo` (127) | `fraseo 2` (110) |
| --- | --- | --- | --- |
| Within 6 dB of the peak, median, bars 30–31 / 43–48 (ms) | 85 / 82 | 50 / 50 | 30 / 30 |
| Level when the next note comes, median (dB under the peak) | 57 / 59 | 22 / 24 | 35 / 31 |
| The same, worst note (dB) | 50 / 39 | 16 / 13 | 20 / 22 |
| Peak step from one note to the next, median (dB) | 0.8 / 0.6 | 1.1 / 0.8 | 1.8 / 2.1 |
| Softest note about the median of its group (dB) | −9.6 / −9.0 | −14.9 / −5.1 | −3.4 / −6.8 |
| Pitch of the eight C6 of bar 30 (cents about C6) | +23 to +36 | +13 to +23 | −18 to +11 |
| The two G♯4 of bar 14: within 6 dB (ms); level between them (dB under the peak) | 82; 34 | 168; 4 | 53; 25 |

`fraseo 2` has overtones and a gap 6–13 dB deeper, and its notes are shorter and differ more from one to the
next (level, start and pitch), because the samples rotate. The user's verdict, 6 Dec 2026: "Mejor."

**`fraseo 3`: the hairpins.** The user on `fraseo 2`: "en la referencia, se escucha claramente la dinámica
subir, no noto tan clara la dinámica en sso" (cursor on bar 30, the pp to ff of bars 30–31). Two causes
measured:

- The hairpin was a line in CC1 values between the steady notes before and after it. In bars 30–31 it began
  on the held pp C6 before the hairpin, 1.7 s ahead of its first sixteenth, and the mark values are not evenly
  spaced in dB: 9 of the 14.5 dB were spent before the first note of the crescendo. What was left rose about
  5 dB under ±2.5 dB of sample rotation. Held notes: −40.5, −29.8, −27.8, −26.6 dB FS (steps +10.7, +2.0,
  +1.2). The flautist rises on every note: C6 sixteenths −22.8 to −18.4, held C6 −19.6, D6 sixteenths −10.3
  to −7.3, held D6 −10.6.
- Tone. On one pitch his loud notes are brighter than his soft ones (harmonics 2–8 about the fundamental: E6
  −27.4 dB soft, −16.8 loud; B5 −19.4, −12.3). In the take E6 went the other way (−19.7 soft, −23.2 loud): on
  several pitches the loud layer of the full-vibrato recording is the duller one.

What `fraseo 3` does (`passage`, for the take `fraseo` only; `medido` and `escrito` come out identical):

- A hairpin runs from its own first note to the note after it, as a straight line in dB between the levels of
  its two marks (`_want_db`, `_mark_of`); held notes are placed from the table at the level the line gives at
  their onset.
- Short notes inside a hairpin run on a straight line in short-note dB between the values of the two marks
  (`SHORT_LAW`, `_short_db`, `_short_cc`). Outside hairpins they keep the value of their mark, which is what
  holds the short-to-held relation of bars 44–48 (+5.5 dB; his +6.1).
- Tried and dropped: short notes following the held notes' steps (pp at CC1 31). The first sixteenths then
  peak at the level of the held pp note (his are 6.2 dB over it) and every steady pp short note falls 4.7 dB.

Bars 30–31, CC1 at the key, `fraseo 2` → `fraseo 3`: C6 sixteenths 65…83 → 46, 48, 50, 52, 54, 56, 58, 61;
held C6 55 → 67 (now the full recording); D6 sixteenths 95…103 → 76, 80, 83, 86; held D6 102 → 55; D6
sixteenths 113…122 → 102, 107, 113, 118; E6 ff 126 unchanged. No vibrato move is left between 116 and 124 s.

| Same fader | Flautist | `fraseo 2` | `fraseo 3` |
| --- | --- | --- | --- |
| Bars 30–31, held notes pp C6, C6, D6, ff E6 (dB FS) | −29.0, −19.6, −10.6, −19.1 | −40.5, −29.8, −27.8, −26.6 | −40.5, −34.1, −30.0, −26.6 |
| Steps between them (dB) | +9.4, +9.0, −8.5 | +10.7, +2.0, +1.2 | +6.4, +4.1, +3.4 |
| C6 sixteenths, first to last (dB FS) | −22.8 to −18.4 | −31.9 to −30.0 | −38.7 to −31.6 |
| Hairpin 118.5–123.2 s, trend of the short notes (dB) | +16.8 | +7.4 | +12.2 |
| The same, held notes (dB) | +9.0 | +1.9 | +4.1 |
| Hairpin 53.3–56.5 s, short notes (dB) | +20.9 | +16.2 | +22.8 |
| Hairpin 175–188.4 s, held notes (dB) | +6.5 | +8.3 | +11.0 |

His E6 at ff is 8.5 dB under his D6 and far brighter (overtones −5.0 dB); his D6 is a loud pitch of his flute
(about 12 dB over C6 at p). The takes keep the patch's own balance between pitches. Held notes outside
hairpins did not move. In the render of `fraseo 3` the seventh D6 sixteenth (122.97 s) fell on the weak sample
of the rotation, −33.9 dB FS between −22.9 and −21.1; on another playback it falls elsewhere.

**`fraseo 3b`: the brighter recording on loud held notes.** `table_measure` now writes `bright` in
`dyn_table.json` (harmonics 2–8 about the first, 0.4–1.05 s into the note, per pitch, recording and CC1;
`overtones_db`), and `passage … TABLE 0.5` charges a loud-layer candidate 0.5 dB for each dB it is duller than
the other recording. Level / overtones at CC1 126 (dB FS / dB), mild | full:

| Pitch | Mild | Full |
| --- | --- | --- |
| E5 | −31.8 / −6.6 | −28.0 / −9.2 |
| A5 | −30.5 / −11.6 | −26.6 / −16.6 |
| B5–C6 | −30.7 / −19.4 | −25.6 / −16.0 |
| D6 | −32.9 / −14.8 | −25.7 / −21.4 |
| E6 | −27.8 / −14.5 | −26.4 / −23.2 |
| F6–F♯6 | −21.3 / −29.2 | −24.5 / −25.0 |
| G6 | −27.2 / −22.8 | −22.3 / −27.3 |
| A6 | −22.8 / −27.4 | ends 0.7 s in |

At weight 0.5, ten held notes move to the mild recording: E6 f at 12.21 and 19.84 s; E6 ff at 123.38, 125.16,
130.36, 140.56 and 143.87 s; E5 ff at 128.60, 135.48 and 142.22 s. E6 gains 8.7 dB of overtones and loses
1.4 dB of level (five notes end more than 2 dB under the wanted level: −27.8 against −25.2); E5 gains 3.6 dB
and loses 1.3. The two E6 that die away (63.83, 137.19 s) stay on the full recording, the one that tapers
evenly (the taper test ignores the tone term). Rendered: E6 ff at 123.38 s −28.0 dB FS with overtones −14.6
(`fraseo 3`: −26.6, −23.2; his −5.0); overtones of the ff notes, median −18.8 (−23.2; his −16.6); of the f
notes −13.0 (−23.4; his −15.5); E6 soft / loud −19.7 / −14.6 (his −27.4 / −16.8). The short notes are the
same in both takes; what differs between their renders there is the state of the rotation.

**The vibrato control** (CC21; folder `vibrato/`, close microphone, controllers still: 20 values on E5, A5,
C6 and E6 at CC1 57 and 112, `mapa_57`, `mapa_112`; the borders on A5, `umbral`; moves inside a note, `mov`).

- It is a selector with fixed bands. Inside a band every value gives the same note, to 0.1 dB and 0.1 cent:
  0–8 a set of its own, 10–47 no vibrato, 50–85 mild, 90–127 full. At 48–49 the bottom layer of the
  recording without vibrato sounds whatever CC1 says, and from 86 to 89 the mild one drops 3–4 dB: edges,
  not used.
- Width of the vibrato, the 12 pitches of the excerpt (± cents; now a column of `dyn_table.json`, `vib_width`):

  | Recording | Soft layer (CC1 42–84) | Loud layer (91–126) | Rate (Hz) |
  | --- | --- | --- | --- |
  | None (10–47) | 0.4–2 (B5, C6: 5) | 1–2 | – |
  | Mild (50–85) | 4–10 | 12–24 | 4.1–5.3 |
  | Full (90–127) | 13–22 | 15–36 | 5.2–5.8 |

  The flautist: 2 to 27 cents, graded, at 4.6 Hz; 27 of his 63 held notes have 8 cents or more at a rate (2
  of the 11 at pp), and the 17 under 0.4 s cannot be read. The full recording at ff (26–36 cents on A5–E6) is
  two to three times his ff vibrato (median 13).
- Crossing a border inside a note starts the other recording from its own beginning while the first one
  fades. Mild to full: the level falls 3–8 dB under where it ends up for about half a second (E6 at CC1 57,
  every 0.15 s: −29.9, −33.3, −35.7, −39.8, −39.2, −37.0, −35.9 dB FS; with a line of one second it reaches
  −45). None to mild: a dip of
  2 dB, then the level of the mild recording, 0 to 9 dB away. A line inside a band (50 to 75, 100 to 127)
  changes nothing. There is no vibrato that opens during a note in this control.
- CC21 0–8 is a fourth set: soft (A5 −42 dB FS at CC1 57, 13 dB under the mild one), a slow wobble (10 cents
  at 3.8 Hz on A5, 3 on E6) and two layers that step at CC1 40/42. Not measured further, not used.
- The recording without vibrato has three dynamics layers of its own, with steps and no fade at CC1 48/50 and
  84/86 (A5: −47.1 at 48, −38.2 at 50; −34.2 at 84, −36.6 at 86). A value has to stay inside one of them
  (`NONE_ZONES`). It tops out 4–8 dB under the level wanted at ff (A5, C6, E6, G6) and, on A5, 1.5 dB under
  the level of p.
- On a short note the band is a gain and nothing else: the same eight samples, 2.9 dB lower on the band
  without vibrato and 2.0 dB lower on the mild one than on the full one (C6 and D6, CC1 46, 57 and 104).
- A change of band at a slurred join (in the 40 ms before the key) leaves the join as it is with the new
  recording on both notes: hole and level within 0.5 dB on 47 of 48 pairs (`cambio`). So the way a note comes
  in under a slur depends on its own recording only.
- A change of band within 100 ms of letting a note go alters its release: a trace of the new recording 8–20 dB
  under the note, or a release 4 dB lower. The lane of `fraseo 4` moves in the last 20 ms before the next key.
- Slurred into, the recording without vibrato takes longer to arrive: over 0.1–0.9 s it sits 1–7.5 dB under
  where it settles (median 4.6), the full one −2 to 2.6 (1.4), the mild one 3.7–8.4 (5.2); soft layer, the 13
  pairs of the table.

**`fraseo 4`: the vibrato follows the player's** (`passage … TABLE 0 0.3`; `plan_phrase` with `width`). In
`fraseo 3` the lane had two values, 62 and 110, and stood at 110 for 88 % of the sounding time: the rule
above, the slur holes and the level match all pulled towards the full recording, and none of them looked at
the vibrato he plays. What changes:

- The recording without vibrato is a third choice for a held note (not on a taper: its layers would step
  under the falling value).
- Each cent between the width of a recording's vibrato on that pitch and layer and the width of his vibrato
  on that note costs 0.3 dB (`WIDTH_COST`); his width counts as 0 where the pitch does not wobble at a rate or
  the note is under 0.4 s (his vibrato takes 0.31 s to open). A level more than 2 dB off counts double from
  there. The vibrato rule, the cost of changing recording inside a slur and the hand-over to the next note's
  recording are gone. The exchange rate is mine; nothing validates it but the ear.
- A tongued short note takes the lowest band that still reaches its peak, with CC1 raised by what the band
  takes off (`_short_rec`): 80 of the 114 on the band without vibrato, 9 on the mild one, 25 on the full one
  (the loudest: there the band is the last 2–3 dB). Peaks against `fraseo 3`: median −0.1 dB.
- The first note has no row in the measurements; its vibrato is read from his audio in `passage` (22.9 cents
  at 5.3 Hz) and listed in the report.

| Same fader, held notes of 0.6 s or more (44) | Flautist | `fraseo 3` | `fraseo 4` |
| --- | --- | --- | --- |
| Held notes on the recording without vibrato / mild / full (of 64) | – | 0 / 5 / 59 | 21 / 22 / 21 |
| Sounding time on each band (%) | – | 0 / 12 / 88 | 27 / 40 / 33 |
| Vibrato width, median (± cents) | 9.6 | 21.8 | 13.1 |
| Notes with 8 cents or more | 26 | 44 | 31 |
| Width apart from his on the same note, median (cents) | – | 10.6 | 4.1 |
| Notes 10 cents or more wider than his | – | 26 | 8 |
| Long notes with vibrato, as `--compare` counts them (%) | 59 | 96 | 70 |
| Vibrato rate (Hz); at its width after (s) | 4.59; 0.31 | 5.37; 0.04 | 5.29; 0.04 |
| Rendered level against the table, 22 tongued notes of 1.2 s or more (median; worst, dB) | – | 0.0; +0.6 | 0.0; +0.8 |
| Hairpin 118.5–123.2 s: held notes / short notes (dB) | +9.0 / +16.8 | +4.1 / +12.2 | +3.9 / +13.8 |
| Hairpin 175–188.4 s, held notes (dB) | +6.5 | +11.0 | +7.9 |
| Dip at a slurred join / at a tongued join (dB) | 7.8 / 34.5 | 3.2 / 25.0 | 2.3 / 25.3 |

What it costs, measured on the render:

- The five ff E6 between 123.4 and 143.9 s are on the mild recording: 12.5 cents (his 7–15; the full one 25) and 8.6 dB
  more overtones, 1.4 dB lower (−27.8 dB FS, 2.5 under the level wanted). That is the trade of `fraseo 3b`.
- Four long notes slurred into (25.7, 26.4, 31.1, 33.0 s) are on the recording without vibrato and sit 1.5 to
  4.1 dB lower over their length than on the full one (which gave them 13–29 cents against his 0–8.5). The
  ten short slurred notes between 152 and 169 s that moved to it come 1.5 dB higher (median).
- The last two C6 of the closing crescendo (185.3, 186.9 s) are on it too, 1.0 and 2.7 dB under the level
  wanted: that crescendo rises 7.9 dB on the held notes instead of 11.0.
- The long pp C6 at 116.5 and 171.6 s play its bottom layer at CC1 42: 1.2 cents, −41.9 dB FS (1.5
  under the level wanted) and 16 dB fewer overtones than before.
- Eight held notes still have 10 cents or more over his: three tapers (the recording that fades evenly is the
  full one), the three ff G6 (20 cents against 4–10: the others are 4–5 dB short there), the A5 slurred into
  at 37.9 s (30 against 6: the other two leave a deeper hole) and the first note (33 against 23).
- The lane has three values (25, 62, 110) and 129 points. It is a staircase because the control is one.

**The gated start of `puerta`: rejected by ear.** The user, 6 Dec 2026: "Ahora queda muy artificial"; it
sounds like a noise gate. Not to be used. Its numbers in the table are the closest to the flautist's, which is
the point to keep: none of these measurements tells whether a start sounds natural. What it did: a tongued
note he drives for 0.2 s or more went down 130 ms early with CC11 at 0 (sent 5 ms before the key), and CC11
opened to 127 20 ms after his onset, so the patch's own start (short sample and hole) was never heard, the
sustain came in on a 10 ms ramp with no tonguing sound, and the tail of the note before was cut 135 ms early.

- The run-up could shrink to 100 ms when the note before was close; under that the note was left ungated.
- The key still had to go down 65 ms after the note before ended when that note was another pitch, or the
  patch slurred into the gated note. A short note before it could be cut to 45 ms sent to leave that room.
- 44 of the 181 notes of the excerpt were gated.
- At ff two zones (D6, E6) still took about 185 ms after the key to reach their level.

**What stays different.**

- The start of a held note: two stages, with no accepted remedy inside this patch.
- The silence between tongued notes: 21–22 dB against his 34.5.
- Repeated short notes: his are 85 ms long, with overtones and silence after them. The patch has the even
  sample of velocity 127 (dull, ringing into the next note) or the rotating ones below it (overtones and a
  cleaner gap, 30 ms long, uneven in level, start and pitch); the rotation cannot be steered.
- One short D6 in eight comes out 10 dB weak, two E6 in eight 9–10 dB, at any velocity from 64 to 126, on a
  different note at each playback.
- A crescendo has a ceiling: held C6, D6 and E6 top out near −26 dB FS on this microphone and fader, so a
  rise is made clearer by starting lower, not by ending higher. His pp to ff of bars 30–31 spans 17 dB on the
  short notes; `fraseo 3` 12.
- Loud notes are not brighter than soft ones the way his are; `fraseo 3b` trades 1.4 dB of level for it on
  E6 and E5 only.
- The vibrato has three sizes and no way from one to another inside a note; `fraseo 4` picks one per note.
- The vibrato is 0.6 Hz faster and is there from the start. On the close microphone CC21 at 50 already reads as
  vibrato on 82–85 % of the long notes (he uses it on 59 %) and at 110 it is wider than his (±17–18 cents
  against ±15).
- Inside one written p his notes spread 10 dB and the takes' 5.6–7.1: he shapes the phrase by more than the step
  between two marks, and the recipe only follows the marks. Part of the takes' spread is the zone-to-zone
  level difference, which is not shaping.
- Slurred joins dip 3–4 dB against his 8.
- A note slurred into still comes in low for half a second on most pairs, 6–9 dB on the better recording, and
  no control changes it.
- Held notes are level in `fraseo`. None of his is: they lean in 5–10 dB over 0.5–0.7 s, decay, or grow to the
  end. CC1 can shape a note only inside one layer, and above 56 that is 0.1 dB a step.
- The vibrato cannot follow the dynamics: CC21 picks one of three recordings.
- He plays 28 cents sharp; the patch is in tune.
- The patches with separate articulations (`Flute Solo - All techniques`, Long, Staccato, Tenuto, Marcato)
  have not been captured or measured; a held note that starts in one piece may be there.

**Where it is.** `A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/07 Flauta anecoica/Flauta anecoica vs
SSO.rpp`: track `REF SSO FL` (the flautist, lowered 14 dB) and track `SSO FL` (close microphone only, fader at
0 dB) with the takes `escrito`, `medido`, `fraseo`, `fraseo 2`, `fraseo 3`, `fraseo 3b` and `fraseo 4`,
`fraseo 4` active. Bars 53–65 of the same track hold the
fast-note examples, one a bar, each starting half a second into the bar: tongued scale at 215, 150 and 107 ms
per note (53–55), slurred at 215, 107, 75 and 60 ms (56–59), repeated C6 at 215, 107 and 90 ms at velocity 127
(60–62), slurred at pp at 107 and 75 ms (63–64), repeated C6 at 107 ms at velocity 110 (65).
`calibracion flauta SSO.rpp` beside it keeps the first single-pitch tests; `calib/`, `lab*/` and `gen*/`
hold what was sent and measured (`gen10/` the takes `escrito`, `medido` and `fraseo`; `gen11/` the same with
`fraseo.json` = the take `fraseo 2`, and `fraseo_plan.json`, the recording, value and level of every held
note; `gen12/` the same with `fraseo.json` = `fraseo 3`; `gen12b/` = `fraseo 3b`; `lab3/` the speed test;
`tabla/` the level table: items, renders and `dyn_table.json`, with `dyn_table.before_bright.json` the copy
from before the brightness column; `ligado/` the velocity and overlap test of slurred notes; `repetidas/` and
`repetidas2/` repeated C6 over velocity, sent length, CC1 and CC21; `sonda17/` the CC17 test; `cortas/` and
`cortas_bajo/` the level of short notes over CC1; `rotacion/` the rotating samples over velocity), `renders/`
the audio (`p16_fraseo`, `p17_fraseo2`, `p18_fraseo3`, `p19_fraseo3b`, `p20_fraseo4`). `gen13/` is the take
`fraseo 4`; `tabla_sin/` the level table of the recording without vibrato (merged into
`tabla/dyn_table.json`; `dyn_table.before_width.json` is the copy from before); `vibrato/` the tests of the
vibrato control, with the scripts that made and read them in `vibrato/scripts/`.

```powershell
python scripts/score-library/patch_lab.py dyn-table OUT_DIR/medido.json TABLE_DIR "SSO FL"
python scripts/score-library/patch_lab.py dyn-table OUT_DIR/medido.json TABLE_DIR_NONE "SSO FL" 25
python scripts/score-library/patch_lab.py dyn-table-measure TABLE_DIR TABLE_DIR_NONE
python scripts/score-library/patch_lab.py passage fl1_6 "SSO - Flute Solo - Total Performance" "SSO FL" REF.wav OUT_DIR TABLE_DIR/dyn_table.json 0 0.3
python scripts/score-library/patch_lab.py passage fl1_6 "SSO - Flute Solo - Total Performance" "SSO FL" REF.wav OUT_DIR TABLE_DIR/dyn_table.json
python scripts/score-library/patch_lab.py passage fl1_6 "SSO - Flute Solo - Total Performance" "SSO FL" REF.wav OUT_DIR TABLE_DIR/dyn_table.json 0.5
python scripts/score-library/patch_lab.py short-gen OUT_DIR "SSO FL"
python scripts/score-library/patch_lab.py short-measure OUT_DIR
python scripts/emulation/midi_takes.py add "SSO FL" fraseo OUT_DIR/fraseo.json --replace
python -I scripts/score-library/anechoic_measure.py --compare fl1_6 "medido=A.wav" "fraseo=B.wav"
python scripts/score-library/patch_lab.py speed "SSO FL LAB" "SSO - Flute Solo - Total Performance" 72 OUT_DIR
python scripts/score-library/patch_lab.py speed-measure OUT_DIR RENDER.wav
```

The table is rendered on the lab track itself: each `tabla_N.json` goes in as a temporary take
(`midi_takes.py add "SSO FL" tabla TABLE_DIR/tabla_N.json --replace`), `tabla_N_render.json` is sent, and the
take is removed at the end. A second Kontakt track created through the bridge closed REAPER once. Without a
table `passage` still writes `fraseo`, with every held note at the value of its mark and no tapers. With the
table it writes `fraseo 3`; a seventh argument (0.5) is the brightness weight of `fraseo 3b`, an eighth
(0.3) the vibrato weight of `fraseo 4`, which needs the table with the recording without vibrato in it. `short-gen`
writes its item, schedule and render request in OUT_DIR and is rendered the same way, as a temporary take.

`passage` works for any track of `anechoic_measure.TRACKS` (oboe, clarinet, bassoon, horn, trumpet, strings);
the dynamics map and the lead times in it are this flute patch's and have to be measured again for another. Set the patch's close microphone first.

## Limits

- Dynamics are the mark in force; hairpins and "cresc." are not interpolated (in the anechoic tables those
  stretches are left out).
- "Parts sounding" counts staves. OpenScore gives each wind player a staff; many PDMX uploads do not, so
  compare trends across corpora, not counts.
- The melody annotation names one part per bar by an editorial convention; a flute doubling the violins an
  octave above is the carrier.
- Composers present are what the open corpora hold: no Barber, no Grieg Holberg, little after 1910 outside
  PDMX. Film scores are absent.
- The anechoic numbers are one slow excerpt, one player per instrument, one frontal microphone, mp3 sources.
  Directivity counts: a horn bell points away from that microphone and a trumpet straight at it. Cello and
  double-bass loud levels rest on 5–6 notes; cello vibrato on 21.
- Not measured yet: the Bruckner 8 and Mahler 1 excerpts of the same recording set (audio and note
  annotations are downloaded; the corpus has no score for them, so there are no written dynamics to label
  with).
- Only the SSO solo flute has been set against its player, on one excerpt, on its close microphone, one
  patch (Total Performance), with nothing validated by ear. The other patches have not.
- The alignment fix covers the first flute (179 of 181 notes). Other parts still have unmatched notes
  (oboes 14 and 13 of 223 and 134, violins 23–26 of 218–265, cello 34 of 327): check them before using
  that part note by note.

## Rebuilding and extending

```powershell
python -I scripts/score-library/build_catalog.py
python -I scripts/score-library/stats.py --json > $null
python -I scripts/score-library/check_parser.py reference-scores/raw/openscore-orchestra/repo/data
python -I scripts/score-library/pdmx_select.py screen
```

- Sources: `MarkGotham/Hauptstimme` (OpenScore Orchestra), `OpenScore/StringQuartets`, PDMX on Zenodo
  (record 15571083: `PDMX.csv`, `mxl.tar.gz`), the Aalto anechoic orchestra recordings and PHENICX-Anechoic.
- A score from anywhere else: put the `.mxl` under `reference-scores/raw/extra/`, list it in
  `raw/extra/index.json` (`id`, `path`, `composer`, `work`) and run `build_catalog.py --only extra`.
- More of PDMX: widen `COMPOSERS` or the checks in `pdmx_select.py`, then `extract`, `screen` and
  `build_catalog.py --only pdmx`.
- The downloaded files are untrusted data: run the scripts from the project root with `python -I` and never
  execute anything inside `reference-scores/raw/`.

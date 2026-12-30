# BRICK MASON

A step-sequencer DAW for the **TrimUI Brick Pro** running KNULLI — built for the
little machine in your pocket. Bricks stack, patterns grow, nothing explodes.

**Status: public beta — Milestone 2** (Dec 30, 2026). Plays real patterns:
64 steps (4 pages × 16) across 8 tracks, with per-step parameter locks.

## What's inside

- **64-step sequencer**, 4 patterns (A–D), per-track length (polymeter)
- **Per-step locks:** note, velocity, probability, conditions
  (every 2nd / 3rd loop, not-first), note repeat (1–8)
- **Unlimited undo/redo**, saved inside the project file
- **Tuning worlds** — 440 / 432 / 528 (middle C = 528 Hz) and the Bliss
  Solfeggio ladder, inherited from the Bliss FM-1 firmware
- **Built-in voices:** kick, snare, hats, bass, pads, flute, FM bells, arp —
  cathedral reverb, soft saturation (hard clipping is banned in this house)
- **Autosave** — your project is written on every change
- An opening ceremony: bricks stack into a pyramid, a gold triangle draws
  itself, and the Eye opens. The crown is 963.

## Install (KNULLI, Ports)

1. Copy the `brick-mason` folder into `roms/ports/` on your card.
2. Copy `Brick Mason.sh` into `roms/ports/` next to it.
3. Launch **Brick Mason** from Ports. First launch renders the opening
   sound once (~7 seconds) and caches it.

No samples required — Mason synthesizes its own voices. If you keep WAVs in
`/userdata/Samples/`, later milestones will put them to work.

## Controls (beta map)

- **D-pad** — move the cursor · **face buttons** — toggle steps
- **SELECT** — cycle edit mode: STEP → NOTE → VEL → PROB → COND → RPT → LEN
- **Shoulders** — change page / adjust in edit modes
- **Start** — play / stop · **Button 8** — undo
- Keyboard mirrors everything when run on a desktop for testing.

## The house rules

Things that grow, weave, or mend — nothing explodes.
Somewhere in the machine there is a mark. It appears once. You'll know it
when you see it.

---

A **Luna** firmware — designed by Caleb Bourn, built with Luna.
© 2026 Caleb Bourn. Beta released for the Brick community to play with.

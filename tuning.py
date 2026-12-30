"""BRICK MASON — tuning.py
Every pitch in the app is born here. Reference worlds + the Bliss ladder.
Caleb's TUNING page: 440 / 432 / 528 (middle C = 528) / LADDER mode.
No meter. Just choices.
"""

# The Bliss FM-1 bank — the nineteen frequencies (Hz), root to crown and friends.
BLISS_LADDER = [
    40.0,    # deep pulse
    111.0,   # the triple-one
    136.1,   # Om
    144.0,
    174.0,   # foundation
    256.0,
    285.0,   # healing
    396.0,   # root - release
    417.0,   # sacral - change
    432.0,   # the warm one
    512.0,
    528.0,   # LOVE - TRANSFORM (middle C in Bliss mode)
    639.0,   # heart - connect
    714.0,
    741.0,   # throat - express
    777.0,
    852.0,   # third eye - order
    888.0,
    963.0,   # crown
]

WORLDS = ("440", "432", "528", "LADDER")


class Tuning:
    def __init__(self, world="528"):
        assert world in WORLDS
        self.world = world

    def freq(self, midi_note):
        """Frequency for a MIDI note under the current world."""
        if self.world == "LADDER":
            # Notes snap to the Bliss bank; C4 area anchors at 528 and the
            # bank extends by octaves in both directions.
            return self._ladder_freq(midi_note)
        if self.world == "528":
            # Middle C (MIDI 60) IS 528 Hz; equal temperament around it.
            return 528.0 * 2.0 ** ((midi_note - 60) / 12.0)
        if self.world == "432":
            return 432.0 * 2.0 ** ((midi_note - 69) / 12.0)
        return 440.0 * 2.0 ** ((midi_note - 69) / 12.0)

    def _ladder_freq(self, midi_note):
        # Map note index onto the bank, wrapping by octaves.
        base = 60  # C4 -> 528 slot
        idx = BLISS_LADDER.index(528.0)
        step = midi_note - base
        pos = idx + step
        octaves, rem = divmod(pos, len(BLISS_LADDER))
        return BLISS_LADDER[rem] * (2.0 ** octaves)

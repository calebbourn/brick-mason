"""BRICK MASON — sequencer.py
The project model: patterns of steps, tracks, p-locks, probability, polymeter.
Plain dicts/lists inside, so history.py can snapshot it and JSON can save it.
"""
import json

TRACK_KINDS = ("kick", "snare", "hats", "bass", "pads", "flute", "arp", "chop")


def empty_step():
    return {"on": False, "note": 60, "vel": 0.9, "prob": 100,
            "cond": "always", "locks": {}}


def empty_pattern(steps=16):
    return {"steps_per_track": {k: steps for k in TRACK_KINDS},
            "tracks": {k: [empty_step() for _ in range(steps)]
                       for k in TRACK_KINDS}}


def new_project(name="First Brick"):
    return {
        "name": name,
        "bpm": 100.0,
        "swing": 0.0,
        "tuning": "528",
        "patterns": {"A": empty_pattern()},
        "arrange": ["A"],
        "mixer": {k: {"vol": 0.8, "pan": 0.0, "mute": False, "solo": False,
                      "eq": [0.0, 0.0, 0.0], "dust": 0.0}
                  for k in TRACK_KINDS},
    }


def save_project(project, path):
    with open(path, "w") as f:
        json.dump(project, f)


def load_project(path):
    with open(path) as f:
        return json.load(f)


def should_fire(step, pass_index, rng):
    """Probability + conditional trigs (the Elektron heart)."""
    if not step["on"]:
        return False
    cond = step.get("cond", "always")
    if cond == "every2" and pass_index % 2 != 0:
        return False
    if cond == "every3" and pass_index % 3 != 0:
        return False
    if cond == "not_first" and pass_index == 0:
        return False
    return rng.random() * 100 < step.get("prob", 100)

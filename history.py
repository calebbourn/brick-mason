"""BRICK MASON — history.py
Unlimited undo/redo (Caleb's law, Dec 29 2026): no floor. Every edit pushes a
compact snapshot of the project state (notes and numbers only — samples are
never copied, just referenced). The stack serializes with the project file,
so the time machine survives Rocket sleeping.
"""
import copy


class History:
    def __init__(self):
        self._undo = []
        self._redo = []

    def push(self, state):
        self._undo.append(copy.deepcopy(state))
        self._redo.clear()

    def undo(self, current):
        if not self._undo:
            return current
        self._redo.append(copy.deepcopy(current))
        return self._undo.pop()

    def redo(self, current):
        if not self._redo:
            return current
        self._undo.append(copy.deepcopy(current))
        return self._redo.pop()

    def depths(self):
        return len(self._undo), len(self._redo)

    def to_data(self):
        return {"undo": self._undo, "redo": self._redo}

    def from_data(self, data):
        self._undo = data.get("undo", [])
        self._redo = data.get("redo", [])

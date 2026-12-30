"""BRICK MASON — Milestone 2: the sequencer heart (Dec 30, 2026).
64 steps (4 pages x 16) per track, per-step note/velocity/probability/
condition/repeat locks, per-track lengths (polymeter), patterns A-D,
unlimited undo/redo, and the Mark: the first G played each session
flashes the Square & Compasses, once, then vanishes (Caleb's ruling).
Opening ceremony unchanged (approved Dec 29). Soft-clip law stands.
"""
import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(HERE, "last-run.log"), "a", buffering=1)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, file=LOG)


log("=== brick mason M2 launch ===")
try:
    import pygame
    import voices as V
    from tuning import Tuning
    import sequencer as SQ
    from history import History
    import opening_render
except Exception as e:  # noqa
    log("IMPORT FAIL", repr(e))
    raise

SR = V.SR
W, H = 1024, 768
INK = (243, 234, 216)
BG = (20, 16, 29)
PANEL = (29, 24, 48)
TQ = (46, 196, 182)
GOLD = (255, 209, 102)
DIMC = (120, 105, 175)
TRACKS = list(SQ.TRACK_KINDS)
LABELS = [t.upper() for t in TRACKS]
DRUMS = ("kick", "snare", "hats")
PROJ = os.path.join(HERE, "project.json")
OLDPROJ = os.path.join(HERE, "project-m1.json")
PAGES = 4
STEPS = 64
MODES = ["STEP", "NOTE", "VEL", "PROB", "COND", "RPT", "LEN"]
CONDS = ["always", "every2", "every3", "not_first"]
RPTS = [1, 2, 3, 4, 6, 8]
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(n):
    return f"{NOTE_NAMES[n % 12]}{n // 12 - 1}"


def to_sound(arr, vol=1.0):
    a = np.tanh(arr * vol) * 0.92
    mono = (a * 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.stack([mono, mono], axis=1))


# ---------------------------------------------------------------- sounds
class SoundBank:
    """Fixed drums + a lazy per-note cache for the melodic voices."""

    def __init__(self, tun):
        self.tun = tun
        self.fixed = {
            "kick": to_sound(V.kick(), 0.85),
            "snare": to_sound(V.snare(), 0.6),
            "hats": to_sound(V.hat(), 0.5),
        }
        self.cache = {}

    def get(self, track, note):
        if track in self.fixed:
            return self.fixed[track]
        key = (track, note, self.tun.world)
        if key in self.cache:
            return self.cache[key]
        f = self.tun.freq(note)
        t0 = time.time()
        if track == "bass":
            arr, vol = V.bass(f, 0.42), 0.55
        elif track == "pads":
            arr, vol = V.pad(f, 1.6), 0.5
        elif track == "flute":
            arr, vol = V.flute(f, 1.1), 0.8
        elif track == "arp":
            arr, vol = V.pluck(f, 0.5), 0.6
        else:  # chop sings as an FM bell until the sampler lands (M4)
            arr, vol = V.bell(f, 0.9), 0.6
        snd = to_sound(arr, vol)
        self.cache[key] = snd
        log("render", track, note, f"{time.time() - t0:.3f}s")
        return snd


# ---------------------------------------------------------------- project
def starter_pattern():
    p = SQ.empty_pattern(STEPS)
    tr = p["tracks"]

    def put(track, step, note=60, vel=0.9, prob=100, cond="always", rpt=1):
        s = tr[track][step]
        s.update(on=True, note=note, vel=vel, prob=prob, cond=cond)
        if rpt != 1:
            s["locks"]["rpt"] = rpt

    for pg in range(4):
        b = pg * 16
        for s in (0, 4, 8, 12):
            put("kick", b + s)
        for s in (4, 12):
            put("snare", b + s)
        for s in range(0, 16, 2):
            put("hats", b + s, vel=0.55 if s % 4 else 0.8,
                prob=75 if pg == 3 else 100)
        put("pads", b, note=60, vel=0.8)
    bassline = [36, None, 36, None, 39, None, 36, None,
                41, None, 39, None, 36, None, 34, None]
    for pg in (0, 1):
        for i, n in enumerate(bassline):
            if n is not None:
                put("bass", pg * 16 + i, note=n + (7 if pg == 1 and i in (8, 10) else 0))
    for i, n in enumerate([72, 76, 79, 76, 81, 79, 76, 72,
                           74, 77, 81, 77, 79, 76, 74, 71]):
        put("arp", 32 + i, note=n, vel=0.75)
    put("chop", 20, note=84)
    put("chop", 28, note=84)
    put("chop", 62, note=88, prob=50)
    put("flute", 48, note=79, vel=0.85)
    put("flute", 56, note=84, vel=0.85, cond="every2")
    return p


def fresh_project():
    proj = SQ.new_project()
    proj["patterns"]["A"] = starter_pattern()
    for name in "BCD":
        proj["patterns"][name] = SQ.empty_pattern(STEPS)
    proj["bpm"] = 100.0
    proj["swing"] = 0.14
    return proj


def load_project():
    if os.path.exists(PROJ):
        try:
            d = json.load(open(PROJ))
            if isinstance(d, dict) and "patterns" in d:
                return d
            if isinstance(d, list) and len(d) == 8:  # M1 grid -> convert
                proj = fresh_project()
                tr = proj["patterns"]["A"]["tracks"]
                for r, row in enumerate(d):
                    for c, on in enumerate(row):
                        if on:
                            tr[TRACKS[r]][c]["on"] = True
                json.dump(d, open(OLDPROJ, "w"))
                log("converted M1 grid to M2 project")
                return proj
        except Exception as e:  # noqa
            log("project load fail", repr(e))
    return fresh_project()


def save_project(proj, hist):
    d = dict(proj)
    d["history"] = hist.to_data()
    json.dump(d, open(PROJ, "w"))


# ---------------------------------------------------------------- the Mark
def draw_mark(screen, alpha):
    """Square & Compasses with the G — gold on a dark disc, center screen."""
    layer = pygame.Surface((W, H), pygame.SRCALPHA)
    cx, cy, r = W // 2, H // 2, 150
    pygame.draw.circle(layer, (16, 12, 26, int(215 * alpha)), (cx, cy), r)
    pygame.draw.circle(layer, (255, 209, 102, int(255 * alpha)), (cx, cy), r, 3)
    g = (255, 209, 102, int(255 * alpha))
    # the Square: two right angles meeting at the bottom point
    pygame.draw.line(layer, g, (cx - 78, cy - 30), (cx, cy + 62), 7)
    pygame.draw.line(layer, g, (cx + 78, cy - 30), (cx, cy + 62), 7)
    pygame.draw.line(layer, g, (cx - 78, cy - 30), (cx - 30, cy - 30), 7)
    pygame.draw.line(layer, g, (cx + 78, cy - 30), (cx + 30, cy - 30), 7)
    # the Compasses: two legs from the top point, spread wider
    pygame.draw.line(layer, g, (cx, cy - 92), (cx - 92, cy + 48), 7)
    pygame.draw.line(layer, g, (cx, cy - 92), (cx + 92, cy + 48), 7)
    pygame.draw.circle(layer, g, (cx, cy - 92), 8)
    screen.blit(layer, (0, 0))
    fnt = pygame.font.Font(None, 92)
    txt = fnt.render("G", True, GOLD)
    a = pygame.Surface(txt.get_size(), pygame.SRCALPHA)
    a.fill((255, 255, 255, int(255 * alpha)))
    txt.blit(a, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    screen.blit(txt, (cx - txt.get_width() // 2, cy - 52))


# ---------------------------------------------------------------- opening
def opening(screen, font_big, font):
    """LOCKED ceremony (approved Dec 29): bricks, triangle, the Eye, 963."""
    wav = opening_render.ensure(os.path.join(HERE, "opening.wav"))
    snd = None
    try:
        snd = pygame.mixer.Sound(wav)
        snd.play()
    except Exception as e:  # noqa
        log("opening sound fail", repr(e))
    t0 = time.time()
    skip = False
    while time.time() - t0 < 4.6 and not skip:
        for e in pygame.event.get():
            if e.type in (pygame.KEYDOWN, pygame.JOYBUTTONDOWN,
                          pygame.JOYHATMOTION):
                skip = True
        screen.fill(BG)
        el = time.time() - t0
        n = min(12, int(el / 0.21) + 1)
        rows = [5, 4, 3]
        drawn = 0
        for ri, cnt in enumerate(rows):
            for bi in range(cnt):
                if drawn >= n:
                    break
                x = 512 - cnt * 55 + bi * 110
                y = 470 - ri * 62
                pygame.draw.rect(screen, TQ if (drawn + ri) % 3 else GOLD,
                                 (x, y, 100, 52), border_radius=6)
                drawn += 1
        if el > 2.5:
            fade = min(1.0, (el - 2.5) / 0.8)
            layer = pygame.Surface((W, H), pygame.SRCALPHA)
            apex = (512, 268)
            base_l = (512 - 305, 545)
            base_r = (512 + 305, 545)
            ga = (255, 209, 102, int(255 * fade))
            pygame.draw.line(layer, ga, apex, base_l, 5)
            pygame.draw.line(layer, ga, apex, base_r, 5)
            pygame.draw.line(layer, ga, base_l, base_r, 5)
            if el > 3.1:
                ef = min(1.0, (el - 3.1) / 0.9)
                cx, cy = 512, 330
                for ang in range(-75, 76, 25):
                    dx = math.sin(math.radians(ang))
                    dy = -math.cos(math.radians(ang))
                    pygame.draw.line(
                        layer, (255, 209, 102, int(200 * ef)),
                        (cx + dx * 78, cy + dy * 40),
                        (cx + dx * 108, cy + dy * 62), 4)
                pygame.draw.ellipse(layer, (243, 234, 216, int(255 * ef)),
                                    (cx - 72, cy - 34, 144, 68))
                pygame.draw.ellipse(layer, (255, 209, 102, int(255 * ef)),
                                    (cx - 30, cy - 30, 60, 60))
                pygame.draw.ellipse(layer, (20, 16, 29, int(255 * ef)),
                                    (cx - 13, cy - 13, 26, 26))
                pygame.draw.ellipse(layer, (243, 234, 216, int(255 * ef)),
                                    (cx - 5, cy - 18, 9, 9))
            screen.blit(layer, (0, 0))
        if el > 2.6:
            txt = font_big.render("BRICK MASON", True, GOLD)
            screen.blit(txt, (512 - txt.get_width() // 2, 120))
            sub = font.render("the crown is 963", True, INK)
            screen.blit(sub, (512 - sub.get_width() // 2, 216))
        pygame.display.flip()
        pygame.time.wait(30)
    if snd:
        snd.fadeout(600)



# ---------------------------------------------------------------- main
def main():
    pygame.init()
    for i in range(pygame.joystick.get_count()):
        j = pygame.joystick.Joystick(i)
        j.init()
        log("joystick", i, j.get_name(), "buttons", j.get_numbuttons(),
            "hats", j.get_numhats(), "axes", j.get_numaxes())
    pygame.mixer.init(frequency=SR, channels=2)
    pygame.mixer.set_num_channels(32)
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Brick Mason")
    font = pygame.font.Font(None, 30)
    font_big = pygame.font.Font(None, 92)
    font_row = pygame.font.Font(None, 26)
    font_small = pygame.font.Font(None, 22)

    proj = load_project()
    hist = History()
    if "history" in proj:
        hist.from_data(proj.pop("history"))
    tun = Tuning(proj.get("tuning", "528"))
    log("building sounds...")
    bank = SoundBank(tun)
    log("sounds ready")
    opening(screen, font_big, font)

    rng = random.Random()
    pat_name = proj.get("arrange", ["A"])[0]
    page = 0
    cx, cy = 0, 0               # cursor: column within page, row (track)
    mode = "STEP"
    playing = False
    master = 0.9
    gstep = 0                   # global step counter
    next_step = 0.0
    pending = []                # (time, track, note, vel) repeat triggers
    mark_shown = False
    mark_until = 0.0
    seen_inputs = set()
    clock = pygame.time.Clock()
    GX, GY, CW, CH, GAP = 150, 118, 50, 56, 4

    def pattern():
        return proj["patterns"][pat_name]

    def step_dur():
        return 60.0 / proj["bpm"] / 4.0

    def cur_step():
        return pattern()["tracks"][TRACKS[cy]][page * 16 + cx]

    def snapshot():
        return {"patterns": proj["patterns"], "bpm": proj["bpm"],
                "swing": proj["swing"], "tuning": proj["tuning"]}

    def restore(snap):
        proj["patterns"] = snap["patterns"]
        proj["bpm"] = snap["bpm"]
        proj["swing"] = snap["swing"]
        proj["tuning"] = snap["tuning"]
        tun.world = snap["tuning"]
        bank.tun = tun

    def edit(mutator):
        hist.push(snapshot())
        mutator()
        save_project(proj, hist)

    def note_input(kind, code):
        k = (kind, str(code))
        if k not in seen_inputs:
            seen_inputs.add(k)
            log("input", kind, code)

    def play_hit(track, note, vel):
        snd = bank.get(track, note)
        ch = pygame.mixer.find_channel(True)
        if ch:
            ch.set_volume(min(1.0, master * vel))
            ch.play(snd)

    def fire_step(track, srec, when, dur):
        nonlocal mark_shown, mark_until
        rpt = srec.get("locks", {}).get("rpt", 1)
        for k in range(rpt):
            pending.append((when + k * dur / rpt, track,
                              srec["note"], srec["vel"]))
        if track not in DRUMS and srec["note"] % 12 == 7 and not mark_shown:
            mark_shown = True
            mark_until = when + 1.4
            log("THE MARK — first G of the session")

    def adjust(delta):
        """D-pad up/down inside an edit mode changes the selected step."""
        s = cur_step()
        tr = TRACKS[cy]
        if mode == "NOTE":
            def m():
                s["note"] = min(108, max(24, s["note"] + delta))
            edit(m)
        elif mode == "VEL":
            def m():
                s["vel"] = round(min(1.0, max(0.1, s["vel"] + delta * 0.1)), 2)
            edit(m)
        elif mode == "PROB":
            def m():
                s["prob"] = min(100, max(5, s["prob"] + delta * 5))
            edit(m)
        elif mode == "COND":
            def m():
                i = CONDS.index(s.get("cond", "always"))
                s["cond"] = CONDS[(i + delta) % len(CONDS)]
            edit(m)
        elif mode == "RPT":
            def m():
                cur = s.get("locks", {}).get("rpt", 1)
                i = RPTS.index(cur) if cur in RPTS else 0
                s.setdefault("locks", {})["rpt"] = \
                    RPTS[(i + delta) % len(RPTS)]
            edit(m)
        elif mode == "LEN":
            def m():
                lens = pattern()["steps_per_track"]
                lens[tr] = min(64, max(1, lens[tr] + delta))
            edit(m)

    def toggle_step():
        s = cur_step()
        def m():
            s["on"] = not s["on"]
        edit(m)

    def move_cursor(dx, dy):
        nonlocal cx, cy, page
        if mode == "STEP":
            cy = (cy + dy) % 8
            nx = cx + dx
            if nx > 15 and page < PAGES - 1:
                page, cx = page + 1, 0
            elif nx < 0 and page > 0:
                page, cx = page - 1, 15
            else:
                cx = max(0, min(15, nx))
        else:
            # edit modes: up/down adjust, left/right walk (pages included)
            if dy:
                adjust(dy * -1 if False else (1 if dy < 0 else -1))
            nx = cx + dx
            if nx > 15 and page < PAGES - 1:
                page, cx = page + 1, 0
            elif nx < 0 and page > 0:
                page, cx = page - 1, 15
            else:
                cx = max(0, min(15, nx))

    def set_pattern(name):
        nonlocal pat_name, gstep
        if name in proj["patterns"]:
            pat_name = name
            proj["arrange"] = [name]
            save_project(proj, hist)
            log("pattern", name)

    run = True
    while run:
        now = time.time()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                run = False
            elif e.type == pygame.KEYDOWN:
                note_input("key", e.key)
                if e.key == pygame.K_ESCAPE:
                    run = False
                elif e.key == pygame.K_RIGHT:
                    move_cursor(1, 0)
                elif e.key == pygame.K_LEFT:
                    move_cursor(-1, 0)
                elif e.key == pygame.K_DOWN:
                    move_cursor(0, 1)
                elif e.key == pygame.K_UP:
                    move_cursor(0, -1)
                elif e.key in (pygame.K_x, pygame.K_z, pygame.K_SPACE):
                    toggle_step()
                elif e.key in (pygame.K_RETURN, pygame.K_LSHIFT):
                    playing = not playing
                    gstep = 0
                    next_step = now
                elif e.key in (pygame.K_TAB, pygame.K_m):
                    mode = MODES[(MODES.index(mode) + 1) % len(MODES)]
                elif e.key == pygame.K_PAGEDOWN:
                    page = min(PAGES - 1, page + 1)
                elif e.key == pygame.K_PAGEUP:
                    page = max(0, page - 1)
                elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    set_pattern("ABCD"[e.key - pygame.K_1])
                elif e.key == pygame.K_u:
                    restore(hist.undo(snapshot()))
                elif e.key == pygame.K_r:
                    restore(hist.redo(snapshot()))
                elif e.key in (pygame.K_EQUALS, pygame.K_MINUS):
                    d = 1 if e.key == pygame.K_EQUALS else -1
                    def m():
                        proj["bpm"] = min(200.0, max(40.0, proj["bpm"] + d))
                    edit(m)
            elif e.type == pygame.JOYHATMOTION:
                note_input("hat", (e.hat, e.value))
                if e.value[0] == 1:
                    move_cursor(1, 0)
                elif e.value[0] == -1:
                    move_cursor(-1, 0)
                if e.value[1] == 1:
                    move_cursor(0, -1)
                elif e.value[1] == -1:
                    move_cursor(0, 1)
            elif e.type == pygame.JOYBUTTONDOWN:
                note_input("button", e.button)
                mods = pygame.key.get_mods()
                if e.button in (0, 1, 2, 3):
                    # Select held (keyboard shift stands in during bench
                    # tests) + face = pattern A-D; plain face = toggle.
                    if mods & pygame.KMOD_SHIFT:
                        set_pattern("ABCD"[e.button])
                    else:
                        toggle_step()
                elif e.button == 6:
                    mode = MODES[(MODES.index(mode) + 1) % len(MODES)]
                    log("mode", mode)
                elif e.button in (7, 9):
                    playing = not playing
                    gstep = 0
                    next_step = now
                elif e.button in (4, 5):
                    if mode == "STEP":
                        page = max(0, min(PAGES - 1,
                                          page + (1 if e.button == 5 else -1)))
                    else:
                        cy = (cy + (1 if e.button == 5 else -1)) % 8
                elif e.button in (10, 11):
                    master = round(master + (0.1 if e.button == 11 else -0.1), 2)
                    master = min(1.0, max(0.1, master))
                    log("master volume", master)
                elif e.button == 8:
                    restore(hist.undo(snapshot()))
                    log("undo")
            elif e.type == pygame.JOYAXISMOTION and abs(e.value) > 0.6:
                note_input("axis", (e.axis, round(e.value)))
        # ---- transport -------------------------------------------------
        if playing and now >= next_step:
            pat = pattern()
            dur = step_dur()
            for tr in TRACKS:
                ln = pat["steps_per_track"][tr]
                pos = gstep % ln
                srec = pat["tracks"][tr][pos]
                if SQ.should_fire(srec, gstep // ln, rng):
                    fire_step(tr, srec, now, dur)
            gstep += 1
            nxt = gstep % 16
            swing = dur * proj["swing"] if nxt % 2 else 0.0
            next_step = now + dur + swing
        if pending:
            due = [p for p in pending if p[0] <= now + 0.005]
            pending = [p for p in pending if p[0] > now + 0.005]
            for _, tr, note, vel in sorted(due):
                play_hit(tr, note, vel)
        # ---- draw --------------------------------------------------------
        screen.fill(BG)
        title = font.render("BRICK MASON", True, GOLD)
        screen.blit(title, (24, 16))
        info = font.render(
            f"PAT {pat_name}  PAGE {page + 1}/4  {int(proj['bpm'])} BPM  "
            f"TUNING {tun.world}  {'PLAYING' if playing else 'STOPPED'}",
            True, TQ)
        screen.blit(info, (330, 16))
        # 64-step playhead strip
        pat = pattern()
        for i in range(STEPS):
            x = 150 + i * 13
            colr = PANEL
            if any(pat["tracks"][t][i]["on"] for t in TRACKS):
                colr = DIMC
            if playing and gstep % STEPS == i:
                colr = GOLD
            if i // 16 == page:
                pygame.draw.rect(screen, colr, (x, 56, 11, 12),
                                 border_radius=2)
            else:
                pygame.draw.rect(screen, colr, (x, 58, 11, 8),
                                 border_radius=2)
        for r, tr in enumerate(TRACKS):
            lab = font_row.render(LABELS[r], True, INK)
            screen.blit(lab, (28, GY + r * (CH + GAP) + 14))
            ln = pat["steps_per_track"][tr]
            for c in range(16):
                gi = page * 16 + c
                x = GX + c * (CW + GAP)
                y = GY + r * (CH + GAP)
                srec = pat["tracks"][tr][gi]
                on = srec["on"]
                if gi >= ln:
                    colr = (16, 13, 24)          # beyond this track's loop
                else:
                    colr = TQ if on else PANEL
                if playing and gstep % ln == gi % ln and gi < ln:
                    if (gstep % STEPS) // 16 == page or True:
                        colr = GOLD if on else (70, 58, 110)
                pygame.draw.rect(screen, colr, (x, y, CW, CH),
                                 border_radius=6)
                if on and tr not in DRUMS:
                    nt = font_small.render(note_name(srec["note"]), True,
                                           (16, 13, 24) if colr != PANEL
                                           else DIMC)
                    screen.blit(nt, (x + 5, y + 5))
                if on and srec.get("prob", 100) < 100:
                    pygame.draw.circle(screen, GOLD, (x + CW - 8, y + 8), 3)
                if c == cx and r == cy:
                    pygame.draw.rect(screen, GOLD, (x, y, CW, CH), 3,
                                     border_radius=6)
        s = cur_step()
        detail = (f"MODE {mode}   {LABELS[cy]} step {page * 16 + cx + 1}: "
                  f"{'ON' if s['on'] else 'off'}  "
                  f"note {note_name(s['note'])}  vel {s['vel']:.1f}  "
                  f"prob {s['prob']}%  cond {s.get('cond', 'always')}  "
                  f"rpt {s.get('locks', {}).get('rpt', 1)}  "
                  f"len {pat['steps_per_track'][TRACKS[cy]]}")
        screen.blit(font_row.render(detail, True, INK), (24, H - 74))
        foot = ("D-PAD move · face: toggle step · SELECT: edit mode "
                "(in a mode, up/down turns the value) · L1/R1: page or row · "
                "L2/R2: volume · START: play")
        screen.blit(font_row.render(foot, True, (189, 179, 217)),
                    (24, H - 40))
        if now < mark_until:
            a = min(1.0, (mark_until - now) / 0.35, (now - (mark_until - 1.4)) / 0.2 + 0.2)
            draw_mark(screen, max(0.15, min(1.0, a)))
        pygame.display.flip()
        clock.tick(60)
    save_project(proj, hist)
    pygame.quit()
    log("clean exit")


if __name__ == "__main__":
    main()

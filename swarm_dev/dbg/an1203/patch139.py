import sys, ast
p = sys.argv[1]
add_now = sys.argv[2] == "1"
s = open(p).read()
def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)

if add_now:   # the TREP_NOW pieces of v136 (not the flight changes)
    rep('''NIGHT_ALT_FEED = _flag("SP_NALT", "1")    # ... one frame thermal, the next colour, flipped as each frame arrives
''', '''NIGHT_ALT_FEED = _flag("SP_NALT", "1")    # ... one frame thermal, the next colour, flipped as each frame arrives
TREP_NOW = _flag("SP_TREP_NOW", "1")      # a plain thermal man whose close-up failed once is reported though another close-up is on its way
''')
    rep('''            if self.zoom_wait is not None and self.zoom_wait[0] == i:
                continue                              # his close-up is on its way: it settles him with a look to know him by
''', '''            if self.zoom_wait is not None and self.zoom_wait[0] == i and not (TREP_NOW and tr.get("zoom_back")):
                continue                              # his close-up is on its way: it settles him with a look to know him by
''')
    rep('''        k = len(self.men) - 1
        tr["man"] = k
        tr["reporter"] = True
        info = dict(day=False, wide=round(q["score"], 3), zoom=0.0, p=round(q["score"], 3), cls=0, dog=0.0, track=q["track"],
''', '''        k = len(self.men) - 1
        tr["man"] = k
        tr["reporter"] = True
        if self.zoom_wait is not None and self.zoom_wait[0] == q["track"]:
            tr["gather_wait"] = True                  # the close-up on its way is now his first look
        info = dict(day=False, wide=round(q["score"], 3), zoom=0.0, p=round(q["score"], 3), cls=0, dog=0.0, track=q["track"],
''')

# (f) thermal report score 0.85 -> 0.80
rep('''TREP_SCORE = float(os.environ.get("SP_TREP_S", 0.85))''', '''TREP_SCORE = float(os.environ.get("SP_TREP_S", 0.80))''')

# (a) a track once read as an animal in a close-up: thermal report after several plain person frames since
rep('''TREP_DOG_BLOCK = _flag("SP_TREP_DOG", "1")   # a close-up that read him as an animal: no thermal report of him
''', '''TREP_DOG_BLOCK = _flag("SP_TREP_DOG", "1")   # a close-up that read him as an animal: no thermal report of him ...
TREP_DOG_HITS = int(os.environ.get("SP_TREP_DOG_HITS", 3))  # ... until the thermal frames have since shown him plainly this often
                                                            # (0: never). Some men show in the infrared close-up only as a dark blob.
TREP_DOG_SCORE = 0.85
''')
rep('''            elif self.day is False and not colour and score >= TREP_HIT_SCORE and tr.get("th_frame") != self.frame_id:
                tr["th_hits"], tr["th_frame"] = tr.get("th_hits", 0) + 1, self.frame_id
''', '''            elif self.day is False and not colour and score >= TREP_HIT_SCORE and tr.get("th_frame") != self.frame_id:
                tr["th_hits"], tr["th_frame"] = tr.get("th_hits", 0) + 1, self.frame_id
                if score >= TREP_DOG_SCORE:
                    tr["plain_since"] = tr.get("plain_since", 0) + 1
''')
rep('''            if s < TREP_SCORE or tr.get("man") is not None or tr.get("dead") or tr.get("prone_seen"):
                continue
''', '''            if s < TREP_SCORE or tr.get("man") is not None or tr.get("prone_seen"):
                continue
            if (tr.get("dead") or (TREP_DOG_BLOCK and tr.get("dogged"))) and not (
                    TREP_DOG_HITS > 0 and s >= TREP_DOG_SCORE and tr.get("plain_since", 0) >= TREP_DOG_HITS):
                continue
''')
rep('''            if TREP_DOG_BLOCK and tr.get("dogged"):
                continue
''', '')
rep('''        elif not ok and best is not None and best[0] != 0 and best[1] >= ZOOM_SCORE:
            tr["dogged"] = tr.get("dogged", 0) + 1
''', '''        elif not ok and best is not None and best[0] != 0 and best[1] >= ZOOM_SCORE:
            tr["dogged"] = tr.get("dogged", 0) + 1
            tr["plain_since"] = 0
''')
rep('''        if tr.get("man") is not None or tr.get("dead") or tr["last_frame"] != self.frame_id:
            return
        l, t, r, b = q["box"]
''', '''        if tr.get("man") is not None or tr["last_frame"] != self.frame_id:
            return
        if tr.get("dead"):
            tr["dead"] = False                        # the thermal frames have shown a person plainly since the "animal" close-up
        l, t, r, b = q["box"]
''')
open(p, "w").write(s)
ast.parse(s)
print("patched", p)

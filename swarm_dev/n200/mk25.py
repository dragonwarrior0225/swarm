"""night_src24 -> night_src25: crew head count (off by default).

  python3 n200/mk25.py n200/night_src24.py n200/night_src25.py

Found 2026-12-08 on the fresh v223 flights (replay rows): the most sure, separate man figures inside the fence in one
thermal frame (score >= 0.8, man class, no dog, overlap <= 0.15 with any other box) equals the crew's true size on 84-86 %
of the nights with a crew of 2 or 3 and exceeded it on 1 night of 238. The agent can therefore know a lower bound of the
crew size that is almost always right.

SP_N_HEAD=1  no report while the men already reported are as many as the most sure figures ever seen in one frame,
             unless the figure was followed in from outside the fence (proof 'entry'): such a report is almost
             always a man reported again.
SP_N_HEAD_S  the score a figure needs to be counted (0.8).
"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep('''N_DEBUG = _flag("SP_N_DEBUG", "0")''',
    '''N_HEAD = int(os.environ.get("SP_N_HEAD", 0))                   # 1: no report once the reported men fill the head count
N_HEAD_S = float(os.environ.get("SP_N_HEAD_S", 0.8))
N_DEBUG = _flag("SP_N_DEBUG", "0")''')

rep('''        self.crew_held = False        # the loop was held for the crew''',
    '''        self.crew_held = False        # the loop was held for the crew
        self.n_head = 0               # the most sure separate man figures seen in one frame''')

rep('''    def _choose(self, seen, tf, hag):
        cands = []
''',
    '''    def _choose(self, seen, tf, hag):
        cands = []
        if N_HEAD:
            sure = [o for o in seen if o["c"] == 0 and o["s"] >= N_HEAD_S and o["d"] <= 0.1 and o["inb"] >= 1.0]
            n_now = sum(1 for o in sure if not any(q is not o and _iou(q["box"], o["box"]) > 0.15 for q in seen))
            if n_now > self.n_head:
                self.n_head = n_now
''')

rep('''            o["why"] = why
''',
    '''            if why is None and N_HEAD and len(self.men) >= self.n_head and not (o.get("proof") or "").startswith("entry"):
                why = "head"
            o["why"] = why
''')

open(dst, "w").write(s)
print("wrote", dst, len(s))

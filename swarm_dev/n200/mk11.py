"""Relaxed report score (v211+): a figure whose track has already been found at >= N_REP_LO - 0.05 on N_REP_LO_HITS
earlier frames is reported at N_REP_LO (0.75) instead of N_REP (0.8).
Why: on the N1 dev set 13 of v208's 23 missed men were blocked by the score alone, with dozens of frames at 0.70-0.79 and
never one at 0.80; offline (dbg/an1206/relax_score.py n1_v208 0.75 3) the rule gains 17 never-reported men and reports 32
earlier, for 3 new false-alarm candidates on 200 seeds.
  python3 n200/mk11.py SRC DST"""
import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:70])
    s = s.replace(old, new)

sub('''N_HITS = int(os.environ.get("SP_N_HITS", 2))''', '''N_REP_LO = float(os.environ.get("SP_N_REP_LO", 0.75))          # ... or this sure, once N_REP_LO_HITS earlier frames found him nearly as sure
N_REP_LO_HITS = int(os.environ.get("SP_N_REP_LO_HITS", 3))
N_HITS = int(os.environ.get("SP_N_HITS", 2))''')
sub('''        tr["rec"].append((p, d))''', '''        if o["c"] == 0 and o["s"] >= N_REP_LO - 0.05:
            tr["near_sure"] = tr.get("near_sure", 0) + 1
        tr["rec"].append((p, d))''')
sub('''            if o["s"] < N_REP:
                why = "score"''', '''            if o["s"] < N_REP and not (o["s"] >= N_REP_LO and tr.get("near_sure", 0) > N_REP_LO_HITS):
                why = "score"''')
if "def _fit(self, o, seen, hag):" in s:
    sub('''        return (o["s"] >= N_REP and y1 - y0 >= N_MIN_PX''', '''        return (o["s"] >= N_REP_LO and y1 - y0 >= N_MIN_PX''')
open(dst, "w").write(s)
print("written", dst)

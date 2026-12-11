"""x5-rule estimate on the natural mix (135 theft + 205 empty) from collect40 dirs: python c40/x5c.py THEFT_DIR [EMPTY_DIR]"""
import json, glob, sys, statistics as st
th = [json.load(open(f)) for f in glob.glob(sys.argv[1] + "/*.json")]
em = [json.load(open(f)) for f in glob.glob(sys.argv[2] + "/*.json")] if len(sys.argv) > 2 else []
m = sum(r["missed"] for r in th); fa = sum(r["fa"] for r in th); fe = sum(r["fa"] for r in em)
mist = (m + fa) * 135 / max(1, len(th)) + (fe * 205 / len(em) if em else 0.0)
mean = (135 * st.mean(r["score"] for r in th) + 205 * (st.mean(r["score"] for r in em) if em else 1.0)) / 340
per = mist / 340
print(f"{sys.argv[1]}: {len(th)} theft seeds (missed {m}, FA {fa}), {len(em)} empty seeds (FA {fe}) -> mistakes/seed {per:.3f}, plain mean {mean:.4f}, x5 ~ {max(0.0, mean - 5 * per):.3f}")

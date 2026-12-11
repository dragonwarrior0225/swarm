"""Fit P(candidate is a man not yet reported) on one replay set's held-back candidates and check it on the other.
   /venv/main/bin/python dbg/an1207/newman_fit.py TRAIN_SET TEST_SET OUT_PICKLE TAU WHYS"""
import sys, pickle
import numpy as np
sys.path.insert(0, "/root/swarm_dev/dbg/an1207")
import newman_feat as NF
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
tr_set, te_set, out, tau, whys = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5].split(",")


def load(w):
    F = np.load(f"/root/swarm_dev/dbg/an1207/rp_feat_{w}.json.feats.npy")
    F = F[F[:, 3] != 2]
    return F[:, 4:], (F[:, 3] == 1).astype(int), F[:, :3]


Xa, ya, ga = load(tr_set)
Xb, yb, gb = load(te_set)
m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
                                   class_weight=None, random_state=0).fit(Xa, ya)
p = m.predict_proba(Xb)[:, 1]
print(f"train {tr_set} n {len(ya)} new {ya.mean():.3f} | test {te_set} n {len(yb)} new {yb.mean():.3f} | AUC {roc_auc_score(yb, p):.3f}")
wi = NF.NAMES.index("why")
for name, code in NF.WHY.items():
    s = Xb[:, wi] == code
    if s.sum() < 20 or yb[s].sum() == 0:
        continue
    print(f"  {name:8s} n {s.sum():5d} new {yb[s].mean():.3f} AUC {roc_auc_score(yb[s], p[s]):.3f} | P>0.5: n {(p[s] > 0.5).sum():4d} new-share {yb[s][p[s] > 0.5].mean() if (p[s] > 0.5).any() else float('nan'):.3f}"
          f" | P>0.7: n {(p[s] > 0.7).sum():4d} new-share {yb[s][p[s] > 0.7].mean() if (p[s] > 0.7).any() else float('nan'):.3f}")
pickle.dump((m, tau, set(whys)), open(out, "wb"))

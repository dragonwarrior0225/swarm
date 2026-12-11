import sys, random, numpy as np, torch
sys.argv = ["x", "--threads", "2"]
torch.set_num_threads(2)
import importlib
from det import Net, load_frames, make_targets, loss_fn, decode, STRIDE
tr = load_frames("data/train/*.pkl.gz")
pos = [f for f in tr if any(b[0] == 0 for b in f["boxes"])][:32]
print("pos frames", len(pos))
def crop(f):
    img = f["img"].astype(np.float32) / 255.
    c, l, t, r, b = [b for b in f["boxes"] if b[0] == 0][0]
    x0 = int(np.clip((l+r)/2 - 160, 0, 640-320)); y0 = int(np.clip((t+b)/2 - 128, 0, 512-256))
    im = img[y0:y0+256, x0:x0+320]
    bx = [(c, l-x0, t-y0, r-x0, b-y0) for c, l, t, r, b in f["boxes"] if l-x0 >= 0 and t-y0 >= 0 and r-x0 <= 320 and b-y0 <= 256]
    return np.ascontiguousarray(im.transpose(2,0,1)), *make_targets(bx, 256, 320), bx
items = [crop(f) for f in pos]
X = torch.from_numpy(np.stack([i[0] for i in items]))
T = [torch.from_numpy(np.stack([i[k] for i in items])) for k in (1,2,3,4)]
m = Net(1); opt = torch.optim.Adam(m.parameters(), 2e-3)
for it in range(150):
    idx = np.random.choice(len(items), 16, replace=False)
    out = m(X[idx]); loss, parts = loss_fn(out, *[t[idx] for t in T])
    opt.zero_grad(); loss.backward(); opt.step()
    if it % 30 == 0: print(it, np.round(parts, 3), flush=True)
m.eval()
with torch.no_grad():
    out = m(X[:4]).numpy()
for k in range(4):
    print("gt", [[round(v) for v in b[1:]] for b in items[k][5] if b[0]==0], "pred", [(d[0], round(d[1],2), [round(v) for v in d[2:]]) for d in decode(out[k], thresh=0.2)[:2]])

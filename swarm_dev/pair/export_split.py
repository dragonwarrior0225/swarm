"""Split a trained pair net (pair/train_pair2.py) into the two ONNX parts the agent runs: pair_back (one crop ->
its 8x4 maps and embedding) and pair_head (stored maps/embeddings of N references vs one query -> N logits).
  python pair/export_split.py MODEL_DIR"""
import sys, torch, torch.nn as nn, torch.nn.functional as F
src = open("/root/swarm_dev/pair/train_pair2.py").read()
ns = {"nn": nn, "torch": torch, "F": F}
exec(src[src.index("class Block(nn.Module):"):src.index("net = Pair(args.width)")], ns)
d = sys.argv[1]
net = ns["Pair"](32); net.load_state_dict(torch.load(f"{d}/best.pt", map_location="cpu")); net.eval()
class Back(nn.Module):
    def __init__(self, p): super().__init__(); self.p = p
    def forward(self, x):
        m = self.p.e.maps(x)
        e = F.normalize(self.p.e.bn(self.p.e.fc(m.mean(dim=(2, 3)))), dim=1)
        return m, e
class Head(nn.Module):
    def __init__(self, p): super().__init__(); self.p = p
    def forward(self, ma, ea, mb, eb):
        cos = (ea * eb).sum(1, keepdim=True)
        z = self.p.h(torch.cat([ma + mb, (ma - mb).abs(), ma * mb, torch.maximum(ma, mb)], 1)).flatten(1)
        return self.p.o(torch.cat([z, cos * self.p.scale], 1))[:, 0]
x = torch.rand(1, 3, 128, 64)
back = Back(net).eval(); head = Head(net).eval()
torch.onnx.export(back, (x,), f"{d}/pair_back.onnx", input_names=["x"], output_names=["maps", "emb"], opset_version=17, dynamo=False)
net.eval(); back.eval(); head.eval()
with torch.no_grad():
    m, e = back(x)
torch.onnx.export(head, (m.repeat(3, 1, 1, 1), e.repeat(3, 1), m.repeat(3, 1, 1, 1), e.repeat(3, 1)), f"{d}/pair_head.onnx",
                  input_names=["ma", "ea", "mb", "eb"], output_names=["logit"], opset_version=17, dynamo=False,
                  dynamic_axes={"ma": {0: "n"}, "ea": {0: "n"}, "mb": {0: "n"}, "eb": {0: "n"}, "logit": {0: "n"}})
# check against the whole net
import onnxruntime as ort, numpy as np
net.eval(); back.eval(); head.eval()
a, b = torch.rand(2, 3, 128, 64), torch.rand(2, 3, 128, 64)
with torch.no_grad():
    ref = net(a, b).numpy()
sb = ort.InferenceSession(f"{d}/pair_back.onnx", providers=["CPUExecutionProvider"]); sh = ort.InferenceSession(f"{d}/pair_head.onnx", providers=["CPUExecutionProvider"])
fa = [sb.run(None, {"x": a[i:i + 1].numpy()}) for i in range(2)]; fb = [sb.run(None, {"x": b[i:i + 1].numpy()}) for i in range(2)]
out = sh.run(None, {"ma": np.concatenate([f[0] for f in fa]), "ea": np.concatenate([f[1] for f in fa]),
                    "mb": np.concatenate([f[0] for f in fb]), "eb": np.concatenate([f[1] for f in fb])})[0]
print("split vs whole max diff", float(np.abs(out - ref).max()))
import os; print({f: os.path.getsize(f"{d}/{f}") for f in ("pair_back.onnx", "pair_head.onnx")})

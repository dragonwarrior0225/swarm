import time, sys, numpy as np, onnxruntime as ort
def bench(path, shape, threads=2, n=8):
    so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    feeds = {}
    for i, inp in enumerate(s.get_inputs()):
        shp = [d if isinstance(d, int) else 1 for d in inp.shape]
        if i == 0 and shape is not None: shp = shape
        feeds[inp.name] = np.random.rand(*shp).astype(np.float32) if "float" in inp.type else np.random.randint(0, 255, shp).astype(np.uint8)
    s.run(None, feeds)
    t = []
    for _ in range(n):
        t0 = time.perf_counter(); s.run(None, feeds); t.append((time.perf_counter() - t0) * 1000)
    return np.median(t), [ (i.name, i.shape, i.type) for i in s.get_inputs()]
for name, shape in [("model_night.onnx", [1, 1, 512, 640]), ("model_night_colour.onnx", [1, 3, 480, 640]), ("model_day.onnx", [1, 3, 480, 640]),
                    ("model_zoom.onnx", [1, 3, 480, 640])]:
    for d in ("v100", "v109"):
        m, ins = bench(f"/root/swarm_dev/{d}/{name}", shape)
        print(f"{d:5s} {name:26s} {m:7.1f} ms")
for name in ("model_reid.onnx", "model_attr.onnx", "model_ref.onnx", "model_pair_back.onnx", "model_pair_head.onnx", "model_dogcheck.onnx"):
    try:
        m, ins = bench(f"/root/swarm_dev/v109/{name}", None, threads=1)
        print(f"v109  {name:26s} {m:7.1f} ms  inputs {ins}")
    except Exception as e:
        print(name, "ERR", str(e)[:100])

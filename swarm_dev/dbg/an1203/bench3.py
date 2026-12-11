import time, numpy as np, onnxruntime as ort
res = {}
paths = ["v100/model_night.onnx", "models/thermal_h/last.onnx"]
sess = {}
for p in paths:
    so = ort.SessionOptions(); so.intra_op_num_threads = 2; so.inter_op_num_threads = 1
    sess[p] = ort.InferenceSession(p, so, providers=["CPUExecutionProvider"])
x = np.random.rand(1, 1, 512, 640).astype(np.float32)
for p in paths: sess[p].run(None, {"x": x})
for rep in range(15):
    for p in paths:
        t0 = time.perf_counter(); sess[p].run(None, {"x": x}); res.setdefault(p, []).append((time.perf_counter() - t0) * 1000)
for p in paths: print(f"{p:32s} median {np.median(res[p]):6.1f} ms  min {min(res[p]):6.1f}")

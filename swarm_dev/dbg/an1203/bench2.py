import time, numpy as np, onnxruntime as ort, sys
for path, shape in [("models/ncol_w25/model.onnx", [1, 3, 480, 640]), ("models/ncol_w25/model_int8.onnx", [1, 3, 480, 640]), ("v100/model_night_colour.onnx", [1, 3, 480, 640]), ("v100/model_night.onnx", [1, 1, 512, 640])]:
    so = ort.SessionOptions(); so.intra_op_num_threads = 2; so.inter_op_num_threads = 1
    s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    x = np.random.rand(*shape).astype(np.float32); s.run(None, {"x": x}); t = []
    for _ in range(10):
        t0 = time.perf_counter(); s.run(None, {"x": x}); t.append((time.perf_counter() - t0) * 1000)
    print(f"{path:36s} {np.median(t):7.1f} ms")

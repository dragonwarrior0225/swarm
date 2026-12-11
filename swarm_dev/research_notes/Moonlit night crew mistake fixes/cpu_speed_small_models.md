# CPU speed-ups for small detectors and re-ID nets on 2 cores, and training small models on synthetic thermal frames

Scope: this file adds to the two earlier catalogues (`/root/swarm_dev/reports/Drone patrol datasets and papers.md` and `/root/swarm_dev/reports/Night group tracking datasets and papers.md`). Items already listed there are named only where needed and are not re-described. These include the ORT threading page, Karimov et al. INT8, PP-PicoDet, NanoDet-Plus, YuNet, FastestDet, RTMDet, EdgeYOLO, YOLOBench, TinyDet, DepGraph, Network Slimming, ScaleKD, CSCWD, PKD, CrossKD, LD, SAHI, ESOD, NWD, RFLA, DotD, SAFit, Scale Match, SCRFD, YOLOX weak augmentation, FastDistill, VKD and OSKT. Web sources were read on 2026-12-08. Local facts were checked on the same day in `/root/swarm_dev/pkg/v228` and in the project memory notes.

## 1. ONNX Runtime on 2 CPU cores: INT8 formats, instruction sets, threads, graph optimisation, FP16, pitfalls

### Takeaway
On a CPU without VNNI, INT8 in ONNX Runtime (ORT) does not speed things up. The dev box is a Broadwell Xeon with AVX2 only. On a non-VNNI Core i9, the same static INT8 QDQ ResNet-50 ran **1.76x slower** than FP32. Dynamic quantization (ConvInteger) is the slowest option of all, and the shipped package still contains one dynamically quantized net (`model_attr.onnx`). INT8 also costs accuracy on tiny objects: in the one ORT study found, AP on objects under 12 px fell 35% and identity switches rose 30%. The free speed-ups to test first:
- replace that dynamically quantized net;
- give the single-thread embedder and refiner sessions the second core;
- test thread spinning and flushing denormals to zero;
- keep FP32 for the detectors.

### Cited Findings

#### Local facts (checked 2026-12-08)
- `model_attr.onnx` (11.0 MB) is dynamically quantized INT8: a byte search finds **20 ConvInteger and 18 DynamicQuantizeLinear nodes**. The same file ships in v100, v223 and v228. The other seven shipped models contain no quantized operators: model_day, model_night, model_night200 (8.5 MB), model_night_colour, model_ref (11.8 MB), model_reid (11.0 MB) and model_zoom. — [pkg/v228](/root/swarm_dev/pkg/v228/model_attr.onnx)
- The project's own timings for dynamically quantized nets on this machine:
  - the garment net was "int8 dynamic quantization (onnxruntime.quantization.quantize_dynamic, QUInt8) … 11.3 MB, same AUC, **34 ms vs 9 ms**";
  - under load, "attr_g int8 **179 ms** vs reid fp32 22 ms";
  - "ncol_w25 int8 (dynamic-quant ConvInteger) costs ~8x ncol_h … **831 vs 102 ms**";
  - the FP32 garment net is 44.8 MB, too big for the 50 MB limit.

  — [project memory, sentinel-standoff-plan.md](/root/.claude/projects/-workspace/memory/sentinel-standoff-plan.md)
- Session settings in the shipped agent:
  - `Detector` uses `intra_op_num_threads = 2` and `inter_op_num_threads = 1`;
  - `Refiner` and `Embedder` (used for both re-ID and attr) use `intra_op_num_threads = 1`;
  - no spinning, denormal or execution-mode options are set.

  — [drone_agent.py, lines ~469-547](/root/swarm_dev/pkg/v228/drone_agent.py)
- The dev CPU is an Intel Xeon E7-8890 v4 (Broadwell). `/proc/cpuinfo` shows avx2, fma and f16c, and no avx512 or VNNI flags. The validator's CPU is not known to me. — local `/proc/cpuinfo`

#### ONNX Runtime quantization documentation
All points below are from the [ORT quantization docs](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html).
- **Dynamic vs static:**
  - "it is recommended to use dynamic quantization for RNNs and transformer-based models" and "static quantization for CNN models";
  - dynamic quantization computes scales at run time: "These calculations increase the cost of inference".
- **Formats:**
  - "S8S8 with QDQ is the default setting and balances performance and accuracy. It should be the first choice."
  - "Only in cases that the accuracy drops a lot, you can try U8U8."
  - "S8S8 with QOperator will be slow on x86-64 CPUs and should be avoided in general."
- **AVX2 saturation:**
  - "On x86-64 machines with AVX2 and AVX512 extensions, ONNX Runtime uses the VPMADDUBSW instruction for U8S8 for performance. This instruction might suffer from saturation issues". The remedy is to "try reduce_range or the U8U8 format";
  - "There is no such issue on other CPU architectures (x64 with VNNI and Arm®)";
  - reduce_range "will quantize the weights to 7 bits" and "is designed for the U8S8 format on AVX2 and AVX512 (non-VNNI) machines".
- **Per-channel:**
  - "Per-channel quantization can improve the accuracy for models whose weight ranges are large";
  - "On AVX2 and AVX512 machines, you will generally need to enable reduce-range as well if per-channel is enabled."
- **Old hardware:** "Old hardware has none or few of the instructions needed to perform efficient inference in int8" and "it is not rare to get worse performance on old devices."
- **Calibration methods:** MinMax, Entropy and Percentile.
- **Pre-processing:** "it is best to perform model optimization during pre-processing instead of during quantization".
- **Accuracy debugging:** `qdq_loss_debug` (`create_weight_matching()`, `create_activation_matching()`) compares float and quantized tensors "to locate where are the biggest differences", then "avoid quantizing these tensors, or choose another quantization/calibration method".
- A Japanese write-up on ORT post-training quantization found that dynamic quantization of a CNN inserted ConvInteger nodes that failed at inference on their build. Their workaround was to quantize only MatMul, and they conclude that static quantization is the right choice for CNNs (search excerpt only; not read in full). — [zenn.dev, ORT INT8 PTQ for CNNs](https://zenn.dev/ux_xu/articles/ort-int8-ptq-cnn)

#### Measured INT8 speed on CPUs
- **"Is INT8 Portable? A Cross-Platform Measurement Study of Quantized Inference on Embedded and Automotive Accelerators" (Shin, KATECH, arXiv, Sep 2026)** — [arXiv 2609.16085](https://arxiv.org/abs/2609.16085)
  - Setup: the identical ResNet-50 INT8 QDQ model on the ORT CPU execution provider (MLAS kernels).
  - Core i9-10900K (x86, **no AVX-512 VNNI**): **9.28 → 16.34 ms, 1.76x slower**.
  - Cortex-A76 (Pi 5, dot-product): 144.95 → 79.08 ms (1.83x faster).
  - Cortex-A78AE (Orin): 38.47 → 18.22 ms (2.11x faster).
  - Cortex-A53 (no dot-product): 680.20 → 1123.02 ms (1.65x slower).
  - The authors' explanation: "Without it, INT8's re-quantization and widening overhead is not amortized by a faster inner product, and INT8 is a pessimization."
  - INT8 predictions agree on only **958-965 of 1000** inputs between targets with different integer kernels, against 1000/1000 for FP32 (ORT 1.23.2 and 1.28.0 used in that part).
  - Latencies are single-run medians without confidence intervals.
- **Instruction-level ceiling (Intel AI DevCon 2018 slides, from a search excerpt):**
  - without VNNI, INT8 convolution needs vpmaddubsw, vpmaddwd and vpaddd: 64 multiply-adds in 3 instructions, "1.33x throughput of F32";
  - VNNI does 64 multiply-adds in 1 instruction, 4x F32;
  - standalone INT8 convolutions measured about 1.5x over FP32 on AVX512_BW.
  - Intel's tuning guide confirms that non-VNNI platforms "require the vpmaddubsw, vpmaddwd and vpaddd instructions".
  - Sources: [Intel slides](https://simplecore.intel.com/nervana/wp-content/uploads/sites/53/2018/05/IntelAIDC18_Formenko_Theatre_052418_final.pdf); [Intel tuning guide](https://www.intel.com/content/www/us/en/developer/articles/technical/tuning-guide-for-ai-on-the-4th-generation.html)
- **QDQ vs QOperator on a laptop CPU (blog; unverified, search excerpt only):** EfficientNetV2-S on an i3-1005G1 ran FP32 58 ms, INT8 QDQ 101 ms, INT8 QOperator 667 ms. The author blames the extra operators added by quantization. — [PlantVillage INT8 notes](https://asprasan.github.io/PlantVillageClassification/site/07_int8_quant/)
- **OpenVINO, not ORT, on recent Intel laptop CPUs (YOLO26n, COCO128, image size not stated, INT8 by NNCF post-training quantization).** These are mAP50-95 and ms per image. — [Ultralytics OpenVINO page](https://docs.ultralytics.com/integrations/openvino/)

  | CPU | FP32 | FP16 | INT8 |
  |---|---|---|---|
  | Core Ultra X7 358H | 0.4734 / 14.35 ms | 0.4771 / 14.23 ms | 0.4720 / 9.99 ms (1.44x) |
  | Core Ultra 7 258V | 16.84 ms | 16.73 ms | 8.62 ms (1.95x) |
  | Core Ultra 7 155H | 13.43 ms | 13.20 ms | 0.4611 / 11.40 ms (1.18x) |

#### INT8 accuracy on tiny objects
- **"Efficient small-object Video Detection via Quantization-Aware Training" (Johannsen, Leiden University bachelor thesis, Aug 2026; not peer reviewed)** — [LIACS thesis](https://theses.liacs.nl/pdf/2025-2026-JohannsenL.pdf)
  - Setup: YOLO11n on XS-VID (mean object 10.6 x 10.6 px), exported to ORT INT8 through the Ultralytics pipeline, MinMax calibration on 500 frames.
  - Detection:
    - AP **0.181 → 0.162 (-10.5%)**; AP50 0.306 → 0.288; AP75 0.185 → 0.154;
    - **AP of extremely small objects (0-12 px) 0.034 → 0.022 (-35%)**;
    - AP of 12-20 px objects 0.073 → 0.057; AP of 20-32 px objects 0.157 → 0.134.
  - Tracking with ByteTrack:
    - MOTA 0.247 → 0.235; IDF1 0.404 → 0.376;
    - **identity switches 1194 → 1556 (+30%)**.
  - Quantization-aware training made results worse (AP 0.106), which the author could not explain. This is probably a pipeline problem, but it means QAT is not automatically a fix.
- A reliability benchmark of post-training quantization reports that "in certain cases, the quantized model suffers significant accuracy drop on some categories or groups (e.g., small object in the object detection)" (search excerpt). — [Benchmarking the Reliability of Post-training Quantization](https://ar5iv.labs.arxiv.org/html/2303.13003)

#### Threads, graph optimisation, FP16, denormals
- **Threads** — [ORT threading docs](https://onnxruntime.ai/docs/performance/tune-performance/threading.html)
  - Intra-op threads default to the number of physical cores.
  - `ORT_SEQUENTIAL` is the default. `ORT_PARALLEL` helps models with many branches and "could also hurt performance on some models without many branches".
  - The inter-op pool "will only be created when session execution mode set to parallel".
  - Spinning is on by default: it "Provides faster inference but consumes more CPU cycles, resources, and power". Keys are `session.intra_op.allow_spinning` / `session.inter_op.allow_spinning` ("0" disables) and `session.intra_op.spin_duration_us`.
  - "It is normally best to not set thread affinity".
  - A global intra-op pool exists "to prevent overheated contentions among session thread pools" (shown in the C API only).
- **Graph optimisation** — [ORT graph optimisation docs](https://onnxruntime.ai/docs/performance/model-optimizations/graph-optimizations.html)
  - All optimisations are on by default.
  - Basic level: constant folding and Conv-Add, Conv-Mul and Conv-BatchNorm fusion.
  - Extended level: Conv-Activation fusion on CPU.
  - Layout level: "NCHWc Optimizer: Optimizes the graph by using NCHWc layout instead of NCHW layout", applied only to the CPU execution provider.
  - Offline-saved optimised models are tied to the hardware: "if model has layout optimized for AVX2, the offline model would require CPUs that support AVX2".
- **FP16 on CPU:**
  - In ORT issue #19437 a maintainer advised that the CPU execution provider is better served by an FP32 model (search summary). — [ORT issue #19437](https://github.com/microsoft/onnxruntime/issues/19437)
  - The ORT float16 page presents conversion mainly as a GPU gain. — [ORT float16 docs](https://onnxruntime.ai/docs/performance/model-optimizations/float16.html)
  - A later commit is titled "FP16 inference performance improvement on CPU" (#25680); its effect was not checked. — [commit](https://app.semanticdiff.com/gh/microsoft/onnxruntime/commit/42869cac54b6f870bbb33894bf0fddcc9b737646)
  - In the OpenVINO table above, FP16 equals FP32 within 1-2%.
- **Denormals:**
  - On x86, denormal (subnormal) floats are handled by slow microcode or software paths. One practitioner saw throughput "fell off a cliff" on an x86 CPU after converting a checkpoint to ONNX and fixed it by flushing denormals to zero. No numbers are given. — [How Denormal Floats Slow Down ML Inference](https://osanj.github.io/post/how-denormal-floats-slow-down-inference)
  - An ORT benchmark sets the session config `session.set_denormal_as_zero = "1"`. — [onnx-extended conv/denormal example](https://sdpython.github.io/doc/onnx-extended/dev/auto_examples/plot_op_conv_denorm.html)

### Inferences

#### How to apply here, in order of expected value
1. **Replace the dynamic INT8 attribute net.**
   - Evidence: ORT recommends static quantization for CNNs, and the project measured this net at 34 ms against 9 ms for its FP32 twin. Each call of `model_attr` is therefore likely about 25 ms more expensive than necessary on the quiet machine, multiplied by the number of calls per 5-decision window.
   - The FP32 twin (44.8 MB) does not fit the size limit. Candidates at ≤ 11 MB:
     - (a) **static QDQ S8S8, `per_channel=True`, `reduce_range=True`**, calibrated with Percentile or Entropy on real close-up crops. On a non-VNNI CPU this may still be slower than FP32 (the i9 result), but it should not pay the run-time activation-scale cost of ConvInteger. This needs measuring.
     - (b) a **narrower FP32 student distilled from attr_g**. Parameters scale with width squared, so about half the width fits in ~11 MB.
     - (c) weights stored compactly and expanded to FP32 at load. This is unverified; see Gaps.
   - First profile the worst window per model, to know how many attribute calls it contains.
2. **Give the single-thread sessions the second core.**
   - The re-ID, attribute and refiner sessions run with one intra-op thread. When they run alone in the decision loop, the other core sits idle.
   - Try `intra_op_num_threads = 2` and measure the worst window. For 64-128 px crops the gain will likely be well below 2x, because thread overhead matters more for small tensors. This is an expectation, not a measurement.
3. **Test spinning off and denormals flushed.**
   - Test `session.intra_op.allow_spinning = "0"` on all eight sessions. Spinning workers of one session can occupy a core while the next session or the Python code runs. The ORT docs say spinning "consumes more CPU cycles".
   - Test `session.set_denormal_as_zero = "1"` together with it, and compare outputs on a replay set.
   - `inter_op_num_threads = 1` has no effect in sequential mode.
4. **Keep the detectors in FP32.**
   - The only tiny-object measurement (XS-VID) shows -35% AP below 12 px and +30% identity switches after ORT INT8 post-training quantization. Those are exactly the far-man and identity failure modes that dominate night mistakes here.
   - INT8 outputs also change between CPUs with different integer kernels (958-965/1000 agreement). Thresholds calibrated on the dev CPU, such as REID_MAP and score cuts, could shift on a different validator CPU.
5. **Only if the validator CPU has VNNI** (AVX512-VNNI or AVX-VNNI): static INT8 becomes a 1.2-2x lever for the large FP32 nets (refiner 11.8 MB, re-ID 11.0 MB), based on OpenVINO YOLO26n at 1.18-1.95x and ARM dot-product cores at 1.83-2.11x. Even then it needs a per-target check.
6. **Do not ship offline layout-optimised (NCHWc) models**, because they are hardware-specific. Keep the default ORT_ENABLE_ALL online optimisation and **do not convert compute to FP16**.
7. **Batch crops.** If one decision sends several crops through re-ID, attribute or refiner, one batched `run` per net cuts per-call overhead. This is an inference with no measured number.

### Gaps
- The validator's CPU model and instruction set, and its ORT version, are unknown to me. They decide whether INT8 can ever help (VNNI) and whether newer FP16 CPU kernels exist.
- No ORT measurement was found of static QDQ vs FP32 for a small stride-4 heatmap detector or a 64-128 px re-ID net on an AVX2-only CPU. It must be measured locally. The i9 ResNet-50 result is the nearest proxy.
- No source was found that lists which ORT INT8 kernels (depthwise conv, Resize, Sigmoid, Concat) are fast on AVX2 vs VNNI, or whether MLAS uses AVX-VNNI (the 256-bit variant).
- **Weight-only storage trick (unverified):** storing weights as INT8 or FP16 and letting ORT constant-fold DequantizeLinear or Cast back to FP32 at load would cut file size at FP32 speed.
  - An ORT commit says a constant feeding DequantizeLinear "is folded" in one pass — [ORT commit 359d9ab](https://app.semanticdiff.com/gh/microsoft/onnxruntime/commit/359d9ab435d78c4c58b91e3342e7db30ce10c1f7).
  - An onnxscript PR notes that optimisers tend to fold away weight quantization — [onnxscript PR #2713](https://github.com/microsoft/onnxscript/pull/2713), seen via a mirror.
  - No document confirms that default ORT sessions fold DequantizeLinear on weights. The session option name for disabling QDQ fusion was not confirmed either. Test it before relying on it.
- Python access to ORT global thread pools is not documented on the threading page.
- No numbers were found for the size of denormal slowdowns in ORT conv nets.

## 2. Structured pruning and knowledge distillation for small detectors and re-ID nets

### Takeaway
Structured channel pruning followed by distillation from the unpruned model is the documented way to cut a detector's FLOPs 3-4x on drone imagery for a few points of AP50. For example, YOLOv8m on VisDrone went from 49.6 to 13.3 GFLOPs with AP50 47.9, a 2.7% drop. Here, the wide far-thermal net (therm_w25) is both the natural teacher and the natural pruning starting point. No new tiny-object-specific distillation numbers were found beyond the earlier catalogues (ScaleKD, CSCWD, PKD, CrossKD, LD).

### Cited Findings
- **"A Novel Compression Framework for YOLOv8: Achieving Real-Time Aerial Object Detection on Edge Devices via Structured Pruning and Channel-Wise Distillation" (Sabaghian, Keyvanrad, Moghadami; arXiv Sep 2025, v3 Dec 2025)** — [arXiv 2509.12918](https://arxiv.org/abs/2509.12918)
  - YOLOv8m on VisDrone: parameters **25.85 M → 6.85 M (-73.51%)**, FLOPs **49.6 G → 13.3 G**, MACs 101 G → 34.5 G.
  - AP50 reaches **47.9**, a drop "by only 2.7%" (whether absolute or relative is not stated).
  - Speed 26 → 45 FPS (device not named); with TensorRT, 68 FPS at AP50 47.6.
- **"Real-Time Small Drones Detection Based on Pruned YOLOv4" (Sensors 2021)** reports 90.5% mAP and processing speed +60.4% over YOLOv4, trained with copy-paste augmentation of small drones. Hardware not checked; search excerpt only. — [PMC8152023](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8152023/)
- **Project context:**
  - Wide vs base cost: "therm_w25 (wide thermal): 3.6x cost of thermal_h". Another note gives therm_w25 as "8.7 MB, ~4.7x time".
  - The wide net's far recall at score ≥ 0.5 against the older thermal_g:
    - 10-14 px: 80% vs 38%;
    - 14-20 px: 92% vs 52%;
    - 20-30 px: 94% vs 79%;
    - "false boxes equal".

  — [project memory](/root/.claude/projects/-workspace/memory/) (sentinel-standoff-plan.md and night notes)
- **Compact re-ID scale points (both unverified, search excerpts only):**
  - OSNet at width 0.25 and input resolution 0.25 has 0.2 M parameters and 5.2 MFLOPs, with 79.1 rank-1 and 56.0 mAP (dataset not clear in the excerpt). — [Combined Depth Space based Architecture Search for Person Re-identification, arXiv 2104.04163](https://arxiv.org/abs/2104.04163)
  - "the inference of our lightest model OSNet-IAP 0.25x takes only 1ms" (hardware not seen). — [Sovrasov and Sidnev, ICPR 2020, arXiv 2003.07618](https://arxiv.org/abs/2003.07618)
- QAT is not automatically safe for tiny objects. In the XS-VID thesis it lowered AP from 0.162 (post-training quantization) to 0.106. — [LIACS thesis](https://theses.liacs.nl/pdf/2025-2026-JohannsenL.pdf)

### Inferences
- **Recipe for the night detector:**
  1. Start from therm_w25.
  2. Prune channels with DepGraph / Torch-Pruning (earlier catalogue) to a FLOP target that fits, for example 1.5-2x thermal_h.
  3. Iterate prune and fine-tune steps on fresh renders.
  4. Distil from the unpruned w25: soft heatmap targets on every render, plus feature imitation at stride 4 and stride 8.

  The Sabaghian result suggests about 3.7x fewer FLOPs for about 3% of AP50. Tiny objects are the most fragile part, so check recall by height bin (6-10, 10-14, 14-20 px) before any flight test.
- **Where to prune:** protect the high-resolution path that carries 7-20 px people. TinyDet (earlier catalogue) found that early-stage capacity matters for small objects. Prune the deep, low-resolution channels first. This is an inference from TinyDet plus the stride-4 output design.
- **Re-ID and attribute nets:** distil into narrower FP32 students rather than quantizing. Sizes around OSNet-0.25 (0.2 M parameters) show that useful embedders can be far below the current 11 MB nets, but their accuracy on thermal and night crops is unknown.
- **Keep pruning structured (whole channels).** No evidence was found that ORT's CPU kernels exploit unstructured zeros, so unstructured sparsity would cut size after compression but not time.

### Gaps
- No measured CPU or ORT latency was found for a pruned tiny detector on 2 cores. The 26 → 45 FPS device in arXiv 2509.12918 is not named.
- No pruning or distillation result was found on tiny persons (TinyPerson, XS-VID) beyond ScaleKD and CSCWD in the earlier catalogue.
- Whether ORT exploits unstructured sparsity was not checked against ORT documentation.
- The OSNet small-width numbers came from search excerpts and could not be tied to a dataset or hardware.

## 3. Fast tiny-object detectors for CPU: latency, small-object accuracy, P2 heads and tiling

### Takeaway
The newest small detectors are design references rather than drop-ins:
- Apache-2.0: DAMO-YOLO-Ns (1.56 GFLOPs at 416, 4.08 ms with OpenVINO on a Xeon 8163) and YOLOX-Nano (1.08 GFLOPs at 416).
- AGPL: YOLO26n (5.5 GFLOPs, 38.9 ms CPU ONNX at 640).

On 10.6 px objects all nano YOLOs score about the same (AP 0.179-0.186). For small objects, input resolution beats extra heads: +25% for 640 → 1280 input against +6% for a P2 layer. Keep the full 640x512 and move FLOPs to stride 4-8, rather than switching architecture family.

### Cited Findings
- **YOLO26 (Ultralytics, 2025-2026)** — [YOLO26 docs](https://docs.ultralytics.com/models/yolo26/)
  - YOLO26n: COCO mAP50-95 **40.9** with NMS / **40.1** end-to-end, **CPU ONNX 38.9 ± 0.7 ms** at 640, 2.4 M parameters, 5.5 GFLOPs. The CPU used for the table is not named.
  - YOLO26s: 48.6 / 47.8 mAP, 87.2 ± 0.9 ms, 9.5 M parameters, 20.9 GFLOPs.
  - Claimed "up to 43% faster CPU ONNX inference" than YOLO11n on an "Intel Xeon CPU @ 2.00 GHz".
  - Design: DFL removed; optional NMS-free one-to-one head.
  - **STAL (Small-Target-Aware Label Assignment)** "maintain[s] positive label coverage for small objects"; ProgLoss shifts training emphasis toward the inference head. No small-object gain is quantified.
  - Licence: AGPL-3.0 or Enterprise.
- **DAMO-YOLO light models** — [DAMO-YOLO repository](https://github.com/tinyvision/damo-yolo); [DAMO-YOLO report, arXiv 2211.15444](https://arxiv.org/abs/2211.15444)
  - All at 416 px input; latency on an Intel 8163 CPU with OpenVINO 2022.3, without post-processing.

  | Model | COCO mAP | Latency | GFLOPs | Parameters |
  |---|---|---|---|---|
  | Ns | 32.3 | 4.08 ms | 1.56 | 1.41 M |
  | Nm | 38.2 | 5.05 ms | 3.69 | 2.71 M |
  | Nl | 40.5 | 6.69 ms | 6.04 | 5.69 M |
- **YOLOX light models (Apache-2.0)** at 416 px. The README gives no CPU latency. — [YOLOX repository](https://github.com/Megvii-BaseDetection/YOLOX)

  | Model | COCO mAP | Parameters | GFLOPs |
  |---|---|---|---|
  | YOLOX-Nano | 25.8 | 0.91 M | 1.08 |
  | YOLOX-Tiny | 32.8 | 5.06 M | 6.45 |
- **Tiny-object parity of nano models (XS-VID, mean object 10.6 px, identical training).** Extremely-small AP is 0.034-0.044 for all of them, so the ~3x FLOPs of the "s" model buys only +0.018 AP. — [LIACS thesis](https://theses.liacs.nl/pdf/2025-2026-JohannsenL.pdf)

  | Model | AP |
  |---|---|
  | YOLOv5n | 0.179 |
  | YOLO11n | 0.181 |
  | YOLOv8n | 0.186 |
  | YOLOv8s | 0.204 |
- **P2 heads and resolution:**
  - **FDM-YOLO (arXiv 2503.04452):** adding a small-object detection layer to YOLOv8s raises 28.5 → 36.7 GFLOPs. Also removing the large-object head gives -40% parameters and **+4 mAP50** over the baseline with "only a minimal increase in computational load". — [FDM-YOLO](https://arxiv.org/abs/2503.04452)
  - **VisDrone (MDPI Applied Sciences 16(7):3559):** raising input resolution 640 → 1280 gave ~25% better small-object detection, against +6% for adding a P2 layer. — [MDPI 2076-3417/16/7/3559](https://www.mdpi.com/2076-3417/16/7/3559)
  - **"Edge-Constrained UAV Small-Object Detection with P2 Enhancement…" (arXiv 2606.09081):** a P2 branch on YOLOX-Nano raised small-object AP by 31.10% (relative). YOLOv5n and YOLOv8n have about 2-3x the parameters and FLOPs of the YOLOX-Nano variants. — [arXiv 2606.09081](https://arxiv.org/abs/2606.09081)
- **QueryDet** (Section 4) is the measured way to get high-resolution small-object heads without paying for them everywhere: 2.3x faster high-resolution detection on VisDrone. SAHI tiling cost and gains are in the earlier catalogue: linear in the number of slices; AP50 25.8 → 29.0 from slicing alone, 38.1 when also trained on slices.

### Inferences
- **Latency transfer:**
  - None of the published latencies is for 640x512 on 2 cores. The tables use unnamed or many-core CPUs, OpenVINO, and 416 or 640 square inputs.
  - 640x512 has 80% of the pixels of 640x640, so convolution cost scales to about 0.8x. Thread count and CPU generation dominate the rest.
  - Benchmark any candidate as ONNX on the two pinned cores with the agent's own session options before training it.
- **What to borrow rather than adopt:**
  - drop or shrink the coarsest level and spend those FLOPs on stride 4/8 (FDM-YOLO);
  - keep full input resolution (MDPI, and YOLOBench in the earlier catalogue);
  - guarantee positive coverage for tiny boxes (YOLO26 STAL);
  - consider a one-to-one NMS-free head if duplicate boxes in crews cause trouble.
- **The project's 1.4 MB heatmap detectors are already in the nano class.** The parity across nano YOLOs on 10.6 px objects suggests that a new architecture family will gain less than training changes (Section 5) and selective high-resolution compute (Section 4).

### Gaps
- No CPU latency at 640x512 on 2 cores was found for YOLO26n, DAMO-YOLO-N*, YOLOX-Nano, NanoDet-Plus or PicoDet.
- No TinyPerson, VisDrone or thermal small-object AP was found for DAMO-YOLO-N* or YOLOX-Nano.
- YOLO26's STAL gain is not quantified.
- No published GFLOPs and VisDrone mAP were found for a YOLOv8n with a P2 head and no P5 head.

## 4. Region-of-interest processing, cascades and early exit

### Takeaway
Running the expensive stage only where it is needed has measured savings:
- 2.3x on VisDrone high-resolution detection (QueryDet);
- 2.5x speed, or 5x fewer pixels for -1% mAP (AutoFocus);
- 5.1-8.7x fewer operations at equal mAP, and 13.0x for -0.8% mAP, using tracker-predicted regions (CaTDet);
- about 2.8x by interleaving a cheap and an expensive feature extractor (Looking Fast and Slow);
- 12-39% from an easy/hard router (DynamicDet).

For this agent the direct application is to run the wide far-thermal net only on the far band and on crops around tracks and near-miss peaks, and to keep the cheap full-frame net for new people.

### Cited Findings
- **QueryDet: "Cascaded Sparse Query for Accelerating High-Resolution Small Object Detection" (Yang, Huang, Wang; CVPR 2022)**
  - Coarse low-resolution predictions select where the high-resolution head runs.
  - On VisDrone it set a new state of the art while making high-resolution detection **2.3x** faster on average.
  - On COCO it was 3.0x faster, with +1.1 AP and +2.0 small-object AP over RetinaNet.
  - Code: [QueryDet-PyTorch](https://github.com/ChenhongyiYang/QueryDet-PyTorch).
  - — [CVPR 2022 paper](https://openaccess.thecvf.com/content/CVPR2022/html/Yang_QueryDet_Cascaded_Sparse_Query_for_Accelerating_High-Resolution_Small_Object_Detection_CVPR_2022_paper.html)
- **AutoFocus: "Efficient Multi-Scale Inference" (Najibi, Singh, Davis; ICCV 2019)**
  - Processes only "FocusChips" that probably hold small objects at finer scales.
  - 47.9% mAP on COCO test-dev at 6.4 images/s on a Titan X (Pascal), about **2.5x** faster than its multi-scale baseline at equal mAP.
  - Pixels processed cut **5x for a 1% mAP drop**.
  - The TPAMI version summarises the method as a 2.5-5x inference speed-up.
  - — [ICCV 2019 paper](https://openaccess.thecvf.com/content_ICCV_2019/html/Najibi_AutoFocus_Efficient_Multi-Scale_Inference_ICCV_2019_paper.html); [TPAMI version](https://pubmed.ncbi.nlm.nih.gov/33577449/)
- **CaTDet: "Cascaded Tracked Detector for Efficient Object Detection from Video" (Mao, Kong, Dally; MLSys 2019)**
  - A cheap proposal net plus a tracker that predicts regions of interest feed an expensive refinement net.
  - KITTI: **5.1-8.7x fewer operations** at the mAP of single-model Faster R-CNN. CityPersons: **13.0x fewer operations for 0.8% mAP loss**.
  - Adds 0.3 frame of delay.
  - A follow-up paper notes that CaTDet "substantially increases detection delay" relative to other Faster R-CNN models.
  - — [arXiv 1810.00434](https://arxiv.org/abs/1810.00434); [delay-metric paper, arXiv 1908.06368](https://arxiv.org/abs/1908.06368)
- **"Looking Fast and Slow: Memory-Guided Mobile Video Object Detection" (Liu, Zhu, White, Li, Kalenichenko; 2019)**
  - Interleaves a heavy extractor with very light ones that "only need to recognize the gist of the scene", fused by a memory module. A learned policy can choose which extractor to run.
  - "up to 70+ FPS on a Pixel 3".
  - A secondary summary gives 0.593 mAP at 72.3 FPS against 0.602 mAP at 25.6 FPS for the prior mobile method (ImageNet VID).
  - — [arXiv 1903.10172](https://arxiv.org/abs/1903.10172)
- **DynamicDet: "A Unified Dynamic Architecture for Object Detection" (Lin et al.; CVPR 2023)**
  - Two cascaded detectors and a router that sends easy images out early.
  - Dy-YOLOv7-W6 beats YOLOv7-E6, D6 and E6E in speed by 12%, 17% and 39% at comparable accuracy.
  - FLOPs at 640 range from 112.4 G with 90% of images exiting early to 181.7 G with all images taking the full route (V100 GPU).
  - — [arXiv 2304.05552](https://arxiv.org/abs/2304.05552); [code](https://github.com/vdigpku/dynamicdet)
- The earlier catalogues already cover SAHI (one band fits, full-frame slicing does not), ESOD (mask-guided crops; warns that data-dependent slicing is slow without a GPU) and TPH-YOLOv5 / CenterNet2 crop rescoring.

### Inferences
- **Concrete patterns:**
  1. **Band plus regions of interest:**
     - Run the cheap net on the full frame every decision.
     - Run therm_w25 only on (a) the far rows where people are 7-20 px tall, and (b) fixed-size crops (for example 128x128 or 160x160) around tracker-predicted positions and around sub-threshold peaks of the cheap net.
     - The saving for the wide net is roughly 1 minus the region area divided by the frame area. Fixed-size crops keep ORT shapes static, which the "sparse" QueryDet operator would not.
  2. **Interleave:** run the full-frame wide net every k-th decision (k = 2-3), and run track crops in between (CaTDet / Looking Fast and Slow).
  3. **Router:** skip the wide net when the cheap net's far-band maximum is below a threshold and no track is predicted there (DynamicDet).
- **Risks:**
  - Cascades can delay the first report and miss new people outside the regions of interest (CaTDet's 0.3-frame delay). Keep the full-frame cheap path for new people unchanged.
  - Train the expensive net on crops of the deployed size. In SAHI, training on slices was what lifted AP50 from 29.0 to 38.1 (earlier catalogue).
- **Order of magnitude:** if the far band is about one third of the frame, a band-only wide net costs about one third of the full-frame w25. Per project notes that is about 1.2-1.6x thermal_h instead of 3.6-4.7x. This is an estimate, not a measurement.

### Gaps
- None of these methods reports CPU timings.
- Crop and resize overhead in Python on 2 cores was not found in any source. It should be small relative to a conv net but must be measured.
- No study was found that measures the miss cost of region-of-interest cascades for newly appearing tiny objects at 2 fps from a moving camera.

## 5. Training small models on synthetic thermal frames

### Takeaway
The published evidence:
- Synthetic data works best as the bulk, with the right randomizations: in domain randomization, fixed lighting cost 6.1 AP and removing textures 4.7 AP.
- Viewpoint matching is decisive: 0.464 → 0.995 mAP50 when render angles follow the camera metadata.
- Real/synthetic mixes have a sweet spot: adding composited thermal objects to real data gave +2.0 mAP, +3.2 with GAN refinement, and too much hurt.
- Training-only tricks lift small objects at zero inference cost: copy-paste oversampling (+7.1% relative small-object AP), collage feeding (Stitcher, 2%+ AP) and tiny-box-aware assignment (SimD: +1.8 AP, +4.1 very-tiny AP on AI-TOD).

If the agent is scored inside the same renderer, as the project's seed-based evaluation suggests, the priority is to cover the renderer's own parameter space. Sensor-physics realism matters only as far as the renderer applies it.

### Cited Findings
- **Domain randomization: "Training Deep Networks with Synthetic Data: Bridging the Reality Gap by Domain Randomization" (Tremblay et al., NVIDIA, CVPR Workshops 2018)** — [arXiv 1804.06516](https://arxiv.org/abs/1804.06516)
  - KITTI car AP50 trained on randomized data only: Faster R-CNN **78.1**, R-FCN 71.5, SSD 46.3. Virtual KITTI only: 79.7, 64.6, 36.1.
  - Randomized data plus fine-tuning on 6,000 real images: **98.5**, stated to beat real-only by 2.1.
  - Ablation (Faster R-CNN, 50K images, baseline 73.7):

    | Removed component | AP change |
    |---|---|
    | Fixed instead of random lights | **-6.1** |
    | Textures removed from the target object | **-4.7** |
    | Half the textures | -2.2 |
    | Data augmentation off | -1.7 |
    | Flying distractors removed | -1.1 |
    | Brightness/contrast augmentation off | -0.1 |
  - Performance "saturates after only about 10K of training images with pretrained weights or after about 50K without pretraining".
- **"Partially fake it till you make it: mixing real and fake thermal images for improved object detection" (Bongini, Berlincioni, Bertini, Del Bimbo; 2021)** — [arXiv 2106.13603](https://arxiv.org/abs/2106.13603)
  - Unity 3D people and cars with a raw thermal shader, composited onto real FLIR frames.
  - FLIR ADAS mAP with a thermal YOLOv3:

    | Training data | mAP |
    |---|---|
    | Real only (8,862 frames) | 73.2 |
    | + composited synthetic | **75.2** |
    | + composited synthetic + box augmentation | 75.6 |
    | + LSGAN-translated synthetic | **76.4** |
  - In a quantity sweep, adding synthetic data beyond 10-20% of the real set size became detrimental (74.2 / 74.1 / 74.0 at 10 / 20 / 50%). The paper's text and table disagree on which subset produced the best result.
- **"Unlocking Thermal Aerial Imaging: Synthetic Enhancement of UAV Datasets" (Barisic Kulas et al., 2025)** — [arXiv 2507.06797](https://arxiv.org/abs/2507.06797)
  - Blender thermal shader with emissivity and Fresnel; objects composited onto real HIT-UAV and MONET thermal backgrounds at 640x512, with the camera angle taken from each background's metadata.
  - Drone-class mAP50 (YOLOv8s): fixed 0° camera **0.464**, random 0-90° **0.981**, metadata-aligned **0.995**.
  - No noise or blur model is used. The code licence is not stated; the paper is CC BY 4.0.
- **"Training with synthetic data for drone detection in thermal imagery" (Liiv et al., SPIE, Aug 2026; abstract only)** — [arXiv 2608.17799](https://arxiv.org/abs/2608.17799)
  - Synthetic-only models generalise poorly to real thermal imagery.
  - "Even small amounts of real IR data substantially reduce domain gaps".
  - Dataset alignment matters more than model scale; feature-space semantic alignment is the strongest predictor of performance.
- **Thermal sensor noise models (all from search excerpts):**
  - an uncooled IR sensor simulator varies non-uniformity, pixel defects and noise — [MDPI Sensors 22(23):9458](https://www.mdpi.com/1424-8220/22/23/9458);
  - stripe fixed-pattern noise fitted to measured data across detector temperatures — [KAIST paper](https://koasas.kaist.ac.kr/bitstream/10203/276418/1/000566102100001.pdf);
  - an ambient-temperature-dependent non-uniformity simulator — [arXiv 2307.12130](https://arxiv.org/abs/2307.12130);
  - stripe noise modelled as a column-wise low-frequency field with a weaker row component — [arXiv 2607.06485](https://arxiv.org/abs/2607.06485);
  - TP-TIO augments training with fixed-pattern noise captured from a uniform wall and with simulated column noise — [arXiv 2012.03455](https://arxiv.org/abs/2012.03455).
- **Copy-paste for small objects: "Augmentation for small object detection" (Kisantal et al., 2019)** — [arXiv 1902.07296](https://arxiv.org/abs/1902.07296)
  - Method: oversample images that contain small objects, and paste the small objects several times while keeping the original image.
  - Small-object detection **+7.1% relative** and instance segmentation +9.7% relative on COCO (Mask R-CNN).
  - Oversampling ratios of 2-4x moved small-object AP from about 0.17 to 0.18.
- **Stitcher: "Feedback-driven Data Provider for Object Detection" (Chen et al., 2020)** — [arXiv 2004.12432](https://arxiv.org/abs/2004.12432)
  - When small objects contribute little to the loss, the next batch is fed 2x2 collages of down-scaled images.
  - "2%+ AP" on COCO, especially for small objects, "with nearly no additional computation".
  - A code mirror lists ResNet-101-FPN 35.6 AP / 19.8 small-object AP → 40.4 / 26.1 (6x schedule); unverified secondary source.
- **SimD: "Similarity Distance-Based Label Assignment for Tiny Object Detection" (Shi et al., 2024)** — [arXiv 2407.02394](https://arxiv.org/abs/2407.02394)
  - A hyper-parameter-free location-plus-shape similarity replaces IoU in assignment.
  - AI-TOD: **+1.8 AP and +4.1 very-tiny AP** over the best competitors. Gains are also reported on AI-TODv2, VisDrone2019 and SODA-D.
  - Tested in the region-proposal stage of Faster R-CNN, Cascade R-CNN and DetectoRS. Code at [cszzshi/SimD](https://github.com/cszzshi/SimD).
- **YOLO26 STAL** keeps positive label coverage for small objects; no number given. — [YOLO26 docs](https://docs.ultralytics.com/models/yolo26/)
- Kieu et al. report that adding GAN-generated thermal pedestrians improves KAIST results even when more real thermal data is available (search excerpt only). — [arXiv 2102.02005](https://arxiv.org/abs/2102.02005)
- Already in the earlier catalogues and not repeated here:
  - SCRFD crop-scale range: hard-face AP 67.32 → 74.47;
  - ForestPersons all-pose training;
  - Archangel: nano models do not over-fit synthetic data;
  - Scale Match; YOLOX weak augmentation for nano models;
  - NWD, RFLA, DotD, SAFit;
  - Karam et al.: no denoising, identical tone mapping in training and test.

### Inferences
- **The test domain is the renderer.** Sim-to-real papers measure gaps to real cameras. If the agent is scored inside the same simulator, the useful parts of that literature are:
  - (a) the randomization ablation, which shows what to vary;
  - (b) viewpoint alignment;
  - (c) real data as a minority supplement for pre-training only. Bongini suggests about 10-20%, in the reverse direction. Licences of real sets are in the earlier catalogue.
- **Render-mix levers, by analogy with Tremblay's ablation:**
  - randomize person-to-background thermal contrast and ambient or moon conditions, the thermal analogue of lighting, whose removal cost 6.1 AP;
  - randomize background thermal texture (removing textures cost 4.7 AP);
  - add warm distractors such as animals and hot ground (-1.1 AP when distractors were removed);
  - match the camera tilt and altitude distribution to the patrol's actual flight lines (0.464 → 0.995 mAP50 with metadata-aligned angles).
- **Small-person oversampling:** copy-paste renderer-masked 7-20 px people 2-4x per training frame (Kisantal), including tight pairs and triplets 0.5-1.5 body widths apart, which helps crew separation, and keep the unpasted originals. In a simulator, rendering such scenes directly is better than pasting.
- **Collage feeding:** when the share of the small-person loss in a batch is low, feed 2x2 collages of down-scaled frames (Stitcher). This costs nothing at inference.
- **Assignment for the stride-4 heatmap heads:**
  - SimD and NWD act on anchor or proposal assignment. As the earlier catalogue notes, that does not transfer directly to centre-point heads.
  - The transferable idea is STAL's: make sure every tiny person yields at least one or two positive cells, using a minimum Gaussian radius of about 1 cell at stride 4.
  - For box-quality heads (the refiner), try SimD or NWD in the regression and quality targets.
- **Data volume:** randomized data saturated at about 10K images (pretrained) to 50K (from scratch) in Tremblay. Past that, unlimited renders are better spent on hard cases: missed heights, false-alarm look-alikes and night crews.
- **Noise:** add sensor noise (fixed-pattern noise, stripes, temporal noise) only to match whatever the renderer's thermal channel actually produces. Measure its frame statistics first. Earlier catalogue evidence says denoising or contrast tricks in preprocessing hurt.

### Gaps
- No study was found that measures detection gains from fixed-pattern or stripe-noise augmentation for thermal person detectors. The noise-model papers target correction or odometry.
- No TinyPerson-specific numbers were found for copy-paste, Stitcher or SimD.
- No quantitative hard-negative-mining result for thermal look-alikes (dogs, deer, hot rocks) was found in this pass.
- Liiv et al.'s numbers (synthetic-only vs few-shot real) are not in the abstract; the full PDF was not read.
- Whether the simulator applies sensor noise, blur or non-uniformity to its thermal frames is not known to me.

## 6. Licences of the code and models (commercial use)

### Takeaway
Use Apache-2.0 or BSD code for anything that ships: YOLOX, PaddleDetection (PicoDet), MMDetection (RTMDet), EdgeYOLO and FastestDet. The licences of DAMO-YOLO and of the research code (QueryDet, CaTDet, SimD, Stitcher) were not checked in this pass. Ultralytics (YOLOv5/8/11/26) and YOLOv10 are AGPL-3.0, and YOLOv7, YOLOv9 and MMYOLO are GPL-3.0. Commercial use under these is possible only under copyleft terms or a paid licence; Ultralytics states that trained models are AGPL by default.

### Cited Findings

| Item | Licence; commercial use | Source |
|---|---|---|
| Ultralytics YOLO26 (and YOLOv5/8/11) | AGPL-3.0 or Ultralytics Enterprise. Models trained on your own data are AGPL-3.0 by default; closed-source use "need[s] an Ultralytics Enterprise License" | [YOLO26 docs](https://docs.ultralytics.com/models/yolo26/) |
| YOLOv10 | AGPL-3.0; commercial use needs AGPL compliance or a purchased licence | [Roboflow YOLOv10 licence page](https://roboflow.com/model-licenses/yolov10) |
| MMYOLO (contains RTMDet and YOLO re-implementations) | GPL-3.0 (differs from the Apache-2.0 upstream PP-YOLOE and MMDetection) | [MMYOLO discussion #977](https://github.com/open-mmlab/mmyolo/discussions/977) |
| YOLOv7, YOLOv9 (original code) | GPL-3.0 (secondary source; unverified) | [YOLO versions overview](https://gboeer.github.io/drafts/yolo_versions) |
| YOLOX | Apache-2.0; yes | [YOLOX repository](https://github.com/Megvii-BaseDetection/YOLOX) |
| FastestDet; RTMDet (MMDetection); EdgeYOLO; DepGraph / Torch-Pruning; Network Slimming | BSD-3; Apache-2.0; Apache-2.0; MIT; MIT (from the earlier catalogue) | `/root/swarm_dev/reports/Night group tracking datasets and papers.md`, Table 5 |
| Thermal aerial synthetic pipeline (larics) | No code licence stated; the paper is CC BY 4.0 | [arXiv 2507.06797](https://arxiv.org/abs/2507.06797) |
| Ultralytics OpenVINO benchmarks | Benchmark page only; OpenVINO is a separate runtime | [Ultralytics OpenVINO page](https://docs.ultralytics.com/integrations/openvino/) |

### Inferences
- Copy *ideas* from AGPL or GPL detectors (STAL, P2 without P5, NMS-free heads, removing DFL) into the project's own training code. Do not ship weights trained with Ultralytics code unless AGPL obligations are acceptable for the submission.
- Distillation, pruning and quantization tools (Torch-Pruning MIT, ORT tooling) do not pass licence obligations to the shipped weights in the way the Ultralytics terms claim for its trainer. That is a reading of the cited terms, not legal advice.

### Gaps
- Not re-checked in this pass:
  - ONNX Runtime: widely reported as MIT, but the licence file was not opened.
  - NNCF and OpenVINO, and YOLOv6.
  - DAMO-YOLO, which is believed to be Apache-2.0.
  - QueryDet, CaTDet, SimD and Stitcher code.
  - Bongini et al. and Kieu et al. data.
- Whether the submission's terms count as "commercial use" under AGPL was not assessed.

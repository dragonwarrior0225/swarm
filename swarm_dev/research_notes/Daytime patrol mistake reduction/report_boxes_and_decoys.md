# Tight, trustworthy person boxes from drone imagery by day, and telling people from decoys

Scope of these notes: a small CPU detector (2 cores, about 50 MB for all models, 500 ms per frame, ONNX runtime) reports one box per person; the box must reach IoU >= 0.5 with the box around the VISIBLE pixels; figures are 15-150 px tall; a 96x96 crop refiner already exists. Years are the first arXiv posting (checked through the arXiv API) unless a venue is named. Items marked "(recalled, not checked)" in the Gaps lists come from memory and were not opened in this session.

## 1. Localisation-quality estimation: IoU-aware heads, box uncertainty, calibration

### Takeaway
Predicting box quality is cheap (one extra convolution or a few-thousand-parameter head) and clearly better than class confidence, but it is only a moderate predictor: the best reported correlations with true IoU are about 0.62-0.66, all measured on COCO-size objects, and no source measured "is IoU >= 0.5?" for figures under 32 px. For tiny figures the IoU itself is fragile (a small shift takes a 6x6 box from 0.53 to 0.06), so a predicted-IoU gate needs a safety margin and post-hoc calibration that includes box size.

### Cited Findings

| Method (year) | Idea | Reported evidence | Cost | Source |
|---|---|---|---|---|
| IoU-Net (2018, ECCV) | Extra head predicts IoU of each box with its ground truth; trained on randomly jittered ground-truth boxes, sampled uniformly over IoU, boxes under 0.5 dropped | For detections with IoU > 0.5: Pearson r with true IoU = 0.617 for predicted IoU vs 0.217 for class confidence. IoU-guided NMS: FPN AP 36.4 -> 37.3, AP90 9.8 -> 13.3 | 0.255 -> 0.305 s per image (about +20 %) on a two-stage GPU detector | [IoU-Net](https://arxiv.org/abs/1807.11590) |
| IoU-aware single-stage detector (2019) | IoU prediction branch on a one-stage detector; score = class score x predicted IoU | COCO AP +1.7 to +1.9, AP75 +2.2 to +2.5; VOC AP80/AP90 +4.6 to +10.2 | One extra output per anchor | [Wu et al.](https://arxiv.org/abs/1912.05992) |
| PAA (2020, ECCV) | Predict IoU of detected boxes; class x IoU score used in NMS | "Significant performance improvements"; record one-stage COCO results at the time | "Only add a single convolutional layer to RetinaNet" | [PAA](https://arxiv.org/abs/2007.08103) |
| GFL (2020, NeurIPS) | Merge quality into the class score (Quality Focal Loss) and predict each box edge as a discrete distribution (Distribution Focal Loss) | 45.0 AP with ResNet-101 vs ATSS 43.6, "higher or comparable inference speed" | No extra branch; edge distributions add a few output channels | [GFL](https://arxiv.org/abs/2006.04388) |
| GFLv2 (2020; CVPR 2021) | Predict IoU from the SHAPE of the four edge distributions: top-4 values + mean of each edge (20 numbers) -> FC(64) -> 1 | "The sharper the distribution, the more accurate the predicted bounding box". AP 40.2 -> 41.1 over GFLv1; +1.9 to +2.1 AP on RetinaNet/FCOS/ATSS. Pearson r with true IoU: FCOS 0.624, ATSS 0.631, GFLv1 0.634, GFLv2 0.660 | "Only thousands of additional parameters" (about 0.003 %); same 19.4 FPS | [GFLv2](https://arxiv.org/abs/2011.12885), [full text](https://ar5iv.labs.arxiv.org/html/2011.12885) |
| VarifocalNet (2020; CVPR 2021) | Class score trained to equal the IoU (IoU-aware classification score, varifocal loss), star-shaped box features, a box refinement branch | About +2.0 AP over FCOS+ATSS across backbones | One head, no extra stage | [VarifocalNet](https://arxiv.org/abs/2008.13367) |
| TOOD (2021, ICCV) | Task-aligned head and task-aligned assignment: the anchor with the best class score is made the one with the best box | 51.1 AP vs ATSS 47.7, GFL 48.2, PAA 49.0, "with fewer parameters and FLOPs" | Training-side change mostly | [TOOD](https://arxiv.org/abs/2108.07755) |
| Mask Scoring R-CNN (2019, CVPR) | A small head regresses the IoU of the predicted mask from mask + features | "Calibrates the misalignment between mask quality and mask score"; consistent gains | Small extra head | [MS R-CNN](https://arxiv.org/abs/1903.00241) |
| KL loss / box regression with uncertainty (2018; CVPR 2019) | Predict a variance per box coordinate (Gaussian), train with KL loss; merge neighbours by variance voting | VGG-16 Faster R-CNN AP 23.6 -> 29.1; ResNet-50-FPN Mask R-CNN AP +1.8, AP90 +6.2 | "Nearly no additional computation" | [KL loss](https://arxiv.org/abs/1809.08545) |
| Gaussian YOLOv3 (2019, ICCV) | Each box coordinate is a Gaussian; localisation uncertainty lowers the score of unreliable boxes | +3.09 mAP KITTI, +3.5 mAP BDD; "significantly reduce the FP and increase the TP"; > 42 fps on GPU | One variance output per box coordinate | [Gaussian YOLOv3](https://arxiv.org/abs/1904.04620) |

- Tiny boxes make IoU unstable: for a 6x6 px object a minor location deviation drops IoU from 0.53 to 0.06; for a 36x36 px object the same deviation only drops it from 0.90 to 0.65 — [NWD paper, 2021](https://arxiv.org/abs/2110.13389), [full text](https://ar5iv.labs.arxiv.org/html/2110.13389)
- Learned box variances are not automatically reliable: "ad-hoc approaches used by seminal object detectors for choosing regression targets during training do not provide wide enough data support for reliable variance learning" (2021, ICLR) — [Harakeh and Waslander](https://arxiv.org/abs/2101.05036)
- Detector confidence calibration depends on box position and box scale; calibrating with the box regression outputs as extra inputs gives "reliable confidence estimates across different locations and scales" (2020) — [Kueppers et al.](https://arxiv.org/abs/2004.13546)
- Simple post-hoc calibrators (Platt scaling, isotonic regression) are "much more powerful and effective than the recent train-time calibration methods"; isotonic regression on D-DETR beats the train-time method Cal-DETR by more than 7 D-ECE on COCO (2024) — [Kuzucu et al.](https://arxiv.org/abs/2405.20459)
- A test framework asks detectors for calibrated scores that reflect both localisation and classification quality (Self-Aware Object Detection, 2023) — [Oksuz et al.](https://arxiv.org/abs/2307.00934)
- Conformal prediction gives per-box coordinate intervals with coverage guarantees; ensemble / quantile-regression versions make the intervals adapt to object size (2024) — [Timans et al.](https://arxiv.org/abs/2403.07263)
- Box stability as a label-free quality signal: good detectors keep box positions under feature-map dropout, poor ones move them; the mean IoU between the two box sets (BoS score) correlates strongly with mAP across test sets, shown for vehicles and pedestrians (2024, ICLR) — [BoS](https://arxiv.org/abs/2403.13803)
- Disagreement between several models (deep ensembles, 2016) or several test-time augmentations (2018) gives usable uncertainty; test-time augmentation "helps to reduce overconfident incorrect predictions" — [Deep ensembles](https://arxiv.org/abs/1612.01474), [TTA uncertainty](https://arxiv.org/abs/1807.07356)
- Small CPU detectors already built on these heads: NanoDet uses Generalized Focal Loss for classification and regression; NanoDet-Plus-m 416x416 = 30.4 COCO mAP, 1.17 M parameters, 2.3 MB (FP16), 8.32 ms on an Intel i7-8700 with OpenVINO; NanoDet-Plus-m-1.5x 416 = 34.1 mAP, 2.44 M parameters, 4.7 MB, 11.5 ms; ONNX export provided — [NanoDet repository](https://github.com/RangiLyu/nanodet)
- PP-PicoDet (2021): 0.99 M parameters gives 30.6 mAP at 123 FPS on a mobile ARM CPU at 320 input; PicoDet-L 3.3 M parameters gives 40.9 mAP — [PP-PicoDet](https://arxiv.org/abs/2111.00902)

### Inferences
- A correlation of 0.62-0.66 means predicted IoU explains under half of the variance of true IoU. As a hard gate at "predicted IoU >= 0.5" it will let bad boxes through; use it as one input to a calibrated probability P(IoU >= 0.5) and report only above a high probability.
- Cheapest fit for the existing 96x96 refiner: (a) add an IoU output trained the IoU-Net way (jitter ground-truth boxes with the detector's real error distribution, sample uniformly over IoU, and here KEEP the boxes under 0.5 because those are the ones to reject); (b) or switch the refiner's four edges to discrete distributions and feed top-k + mean to a 64-unit layer (GFLv2). Both add thousands of parameters and no measurable time.
- Calibrate after training with isotonic regression on held-out flights, with figure height in pixels and a "partly hidden" flag as extra inputs (Kueppers 2020, Kuzucu 2024). Size matters most: simple geometry says a 6x15 px figure shifted 2 px sideways has IoU exactly 0.50, and a box 2 px too big on every side has IoU 0.47; the same errors on a 60x150 px figure leave IoU above 0.9.
- A label-free second opinion: run the refiner on 3-5 jittered crops (shift / scale / flip) and take the mean pairwise IoU of its outputs. This transfers the BoS and TTA-uncertainty idea to single boxes; cost is 3-5 refiner passes on 96x96 crops, far inside 500 ms. It is an untested transfer: BoS was validated per dataset, not per box.
- Variance heads (KL loss, Gaussian YOLO) cost nothing at run time but, given the Harakeh caution, should be checked on held-out data before being trusted as a gate.

### Gaps
- No source measured how well predicted IoU or box variance separates IoU >= 0.5 from < 0.5 for objects under 32 px; all correlation numbers above are COCO, mostly for boxes already above 0.5.
- No published calibration result for a NanoDet / PicoDet-size network.
- (Recalled, not checked) YOLOX trains its objectness output against IoU, PP-YOLO has an "IoU aware" branch, YOLOv6/YOLOv8 use task-aligned assignment with distribution focal loss; the abstracts ([YOLOX](https://arxiv.org/abs/2107.08430), [PP-YOLO](https://arxiv.org/abs/2007.12099), [YOLOv6](https://arxiv.org/abs/2209.02976)) do not state these details or their separate gains.
- Gaussian YOLOv3's exact false-positive reduction percentages were not checked.

## 2. Box refinement: cascades, crop-and-refine, test-time augmentation, temporal fusion, masks, small SAM models

### Takeaway
The best-supported way to raise IoU is a second (and third) regressor trained on the output distribution of the stage before it; re-running the same regressor gives almost nothing and can make good boxes worse. Promptable segmenters small enough to matter (MobileSAM, EdgeSAM, EfficientSAM, TinySAM: about 10 M parameters) are too slow or too big for the run-time budget and are weakest on small objects; they are offline labelling tools here, and a tiny mask or edge-distribution head on the existing crop refiner is the practical route.

### Cited Findings

Cascade / iterative refinement
- Applying one regressor repeatedly ("iterative BBox") gives 34.9 -> 35.4 AP only; a regressor trained at IoU 0.5 "actually degrades bounding boxes of IoU larger than 0.85", and "usually, there is no benefit beyond applying" it twice. Stage-specific regressors trained on the resampled boxes give 34.9 -> 38.9 AP with the gain concentrated at high IoU (AP50 +0.8, AP80 +6.1, AP90 +8.7); three stages are the best trade-off; "a single detector can only be optimal for a single quality level" (2017; CVPR 2018) — [Cascade R-CNN](https://arxiv.org/abs/1712.00726), [full text](https://ar5iv.labs.arxiv.org/html/1712.00726)
- The same warning from another group: "bounding box regression may degenerate the localization of input bounding boxes if applied for multiple times"; using predicted IoU as the objective and refining by gradient steps (5 steps, top 100 boxes) gives FPN AP 36.4 -> 38.0 and AP90 9.8 -> 14.6 (2018) — [IoU-Net](https://ar5iv.labs.arxiv.org/html/1807.11590)
- Side-Aware Boundary Localization (2019; ECCV 2020): locate each box side by bucket classification, then fine regression inside the bucket; +3.0 AP on Faster R-CNN, +1.7 on RetinaNet, +0.9 on Cascade R-CNN — [SABL](https://arxiv.org/abs/1912.04260)
- Dynamic R-CNN (2020, ECCV): raise the IoU threshold and tighten the regression loss during training as box quality improves; +1.9 AP and +5.5 AP90 on ResNet-50-FPN "with no extra overhead" — [Dynamic R-CNN](https://arxiv.org/abs/2004.06002)
- SimCC (2021; ECCV 2022): predict a coordinate as a classification over sub-pixel bins on each axis; "outperforms heatmap-based counterparts, especially in low-resolution settings by a large margin" (pose estimation) — [SimCC](https://arxiv.org/abs/2107.03332)
- Variance voting: with per-coordinate variances, neighbouring boxes are merged weighted by their certainty, "which further improves the localization performance" (2018; CVPR 2019) — [KL loss](https://arxiv.org/abs/1809.08545)

Test-time augmentation and box fusion
- Weighted boxes fusion (2019): instead of keeping one box, build an averaged box from all overlapping boxes using their confidence scores; top results in Open Images and COCO challenge tracks — [WBF](https://arxiv.org/abs/1910.13302)
- A drone detector that combined an extra tiny-object head, multi-scale testing and multi-model fusion reached 39.18 AP on VisDrone test-challenge, about 7 points over its YOLOv5 baseline (2021) — [TPH-YOLOv5](https://arxiv.org/abs/2108.11539)

Temporal fusion
- Seq-NMS (2016): use high-scoring detections in nearby frames to raise the scores of weaker detections of the same object — [Seq-NMS](https://arxiv.org/abs/1602.08465)
- REPP (2020): a learned similarity links detections across frames; improves video detectors and lets "efficient still image detectors, such as YOLO" give results comparable to much heavier detectors, with "low resource requirements" — [REPP](https://arxiv.org/abs/2009.11050)
- Tracking from a moving camera benefits from camera-motion compensation and a Kalman state that holds box width and height directly (2022) — [BoT-SORT](https://arxiv.org/abs/2206.14651)

Segmentation-assisted boxes
- RDSNet (2019; AAAI 2020): a "mask based boundary refinement module for more accurate bounding boxes"; pixel-level information "refines the localization accuracy of objects" — [RDSNet](https://arxiv.org/abs/1912.05070)
- Copy-paste of segmented instances as augmentation raised COCO box AP by +1.5 over the previous best (2020; CVPR 2021) — [Copy-Paste](https://arxiv.org/abs/2012.07177)

Small promptable segmenters: size, speed, small-object quality

| Model (year) | Size | Speed as published | Quality notes | Source |
|---|---|---|---|---|
| SAM ViT-H (2023) | 615 M parameters (encoder 611 M) | 456 ms on one GPU | Reference | [MobileSAM repo](https://github.com/ChaoningZhang/MobileSAM) |
| FastSAM (2023) | 68 M parameters (CNN detector with a segmentation branch) | "50 times higher run-time speed" than SAM; 64 ms per the MobileSAM authors | Mask AP small 23.9 with ViTDet boxes | [FastSAM](https://arxiv.org/abs/2306.12156), [EdgeSAM tables](https://arxiv.org/html/2312.06660v3) |
| MobileSAM (2023) | 9.66 M parameters (encoder 5 M + decoder 3.876 M) | 12 ms on one GPU; "around 3s" on a Mac i5 CPU; ONNX export script | COCO box-prompt mIoU 74.4 (SAM 77.3); mask AP small 26.9 vs SAM 33.6 | [MobileSAM repo](https://github.com/ChaoningZhang/MobileSAM), [EdgeSAM tables](https://arxiv.org/html/2312.06660v3) |
| EdgeSAM (2023) | 9.6 M parameters, 22.1 GFLOPs at 1024x1024 | 38.7 FPS on iPhone 14, 164.3 FPS on RTX 2080 Ti; MobileSAM 4.9 FPS on the same phone | COCO box-prompt mIoU 76.7; mask AP small 29.6 (overall 42.2) with ViTDet boxes | [EdgeSAM](https://arxiv.org/abs/2312.06660), [tables](https://arxiv.org/html/2312.06660v3) |
| EfficientSAM (2023; CVPR 2024) | Light ViT encoders pretrained by masked image pretraining (SAMI) | Not in abstract | About +4 AP on COCO/LVIS zero-shot instance segmentation over other fast SAM models; mask AP small 26.7 (Ti) | [EfficientSAM](https://arxiv.org/abs/2312.00863), [EdgeSAM tables](https://arxiv.org/html/2312.06660v3) |
| TinySAM (2023) | Distilled + post-training quantised | "Orders of magnitude computational reduction"; 2x faster "everything" mode | Not in abstract | [TinySAM](https://arxiv.org/abs/2312.13789) |
| RepViT-SAM (2023) | CNN encoder | "Nearly 10x faster inference" than MobileSAM | "Significantly better zero-shot transfer" than MobileSAM | [RepViT-SAM](https://arxiv.org/abs/2312.05760) |
| EfficientViT-SAM (2024) | EfficientViT encoder | 48.9x TensorRT speed-up over SAM-ViT-H on an A100 GPU | "Without sacrificing performance" | [EfficientViT-SAM](https://arxiv.org/abs/2402.05008) |
| PicoSAM2 (2025) | 1.3 M parameters, 336 M MACs; 1.22 MB quantised | 14.3 ms on a Sony IMX500 sensor | 51.9 % mIoU COCO, 44.9 % LVIS (depthwise U-Net distilled from SAM 2) | [PicoSAM2](https://arxiv.org/abs/2506.18807) |

- With detector-provided boxes, every SAM-family model is clearly worse on small objects than overall: SAM mask AP 46.1 vs AP-small 33.6; EdgeSAM 42.2 vs 29.6; MobileSAM 39.4 vs 26.9 — [EdgeSAM tables](https://arxiv.org/html/2312.06660v3)
- On overhead imagery SAM "does often generalize well ... although it fails in some cases due to the unique characteristics of overhead imagery and its common target objects" (2023) — [Segment anything, from space?](https://arxiv.org/abs/2304.13000)
- SAM's masks are coarse on fine detail; HQ-SAM (2023) adds a learned high-quality output token, trained on 44K fine masks in 4 hours on 8 GPUs — [HQ-SAM](https://arxiv.org/abs/2306.01567)

### Inferences
- If the 96x96 refiner is run twice, the second pass should be a separately trained network (or separate weights) whose training boxes are the first pass's outputs; re-running the same weights is expected to give about +0.5 AP at best and can loosen already-tight boxes (Cascade R-CNN, IoU-Net). Two tiny stage-specific refiners cost a few MB and a few ms.
- Train the refiner on the detector's true error distribution for each size bucket, not on generic jitter: "optimal for a single quality level" implies a refiner trained on mild jitter underperforms on the sloppy boxes that small or half-hidden figures produce.
- Edge-as-distribution outputs (SABL buckets, SimCC bins, GFL distributions) suit a 96x96 crop well: sub-pixel output on a low-resolution input, and the distribution shape doubles as a quality signal (section 1).
- MobileSAM-class models do not fit: 9.66 M parameters is about 39 MB in 32-bit floats (most of the 50 MB budget) and about 3 s on a laptop CPU is six times the frame limit. EdgeSAM at 22.1 GFLOPs is roughly 7 times the largest NanoDet-Plus (2.97 GFLOPs), so it would also break the limit on 2 cores. Use these only offline: to produce tight visible-pixel masks / boxes for training labels where the simulator does not give them, or as a teacher for a tiny mask head.
- PicoSAM2 fits the budget (1.22 MB) but its 51.9 % mIoU is far below the 74-77 % of the 10 M-parameter models, so a box taken from its mask would be loose; a mask head trained specifically on person crops from the simulator should beat a generic promptable model of that size.
- Mask-then-box is attractive for hidden figures because the visible-pixel box IS the mask's bounding box; a 24x24 or 48x48 mask head on the refiner crop plus a predicted mask-IoU output (Mask Scoring R-CNN) gives both the box and a quality score. No source measured this for 15-50 px people.
- Box fusion over flips / scales of the crop (WBF style averaging weighted by predicted IoU, or variance voting) is cheap on a 96x96 crop. Averaging helps only when errors are unbiased; a systematic error (box includes the hidden legs) is not removed by averaging.
- Temporal fusion: the report must be a box on one frame, so fuse only what is stable across frames (box width and height after motion compensation, identity, score) and take position from the current frame. A moving drone needs camera-motion compensation before any Kalman smoothing.

### Gaps
- No published x86 CPU / ONNX-runtime latency for EdgeSAM, EfficientSAM, TinySAM or RepViT-SAM was found; the only CPU figure is MobileSAM's "around 3s" on a Mac i5.
- The parameter counts of EfficientSAM-Ti/S and TinySAM were not confirmed (a secondary table listed TinySAM and EdgeSAM both at 9.7 M parameters and 37.0 MB, which looks like a copy error).
- No evidence was found that any SAM-family model improves box tightness for people 15-50 px tall; the AP-small numbers point the other way.
- Numeric gains for WBF and for flip / multi-scale test-time augmentation on small objects were not checked (the WBF abstract gives none).
- (Recalled, not checked) Mask R-CNN's multi-task training raises box AP by about one point over the same detector without the mask branch ([Mask R-CNN](https://arxiv.org/abs/1703.06870)).

## 3. Visible-part (modal) versus full-body (amodal) boxes for occluded pedestrians

### Takeaway
Pedestrian research mostly targets full-body boxes and uses the visible box as a helper; published visible-box accuracy is only reported at detection level (CrowdHuman: 85.6 AP at best baseline), not as IoU statistics. The transferable lesson is to predict the visible box explicitly (paired full + visible outputs or visibility supervision), because a full-body box on a half-hidden person sits exactly on the 0.5 IoU limit.

### Cited Findings
- CrowdHuman (2018): 15,000 / 4,370 / 5,000 train / val / test images, about 470K people in train + val, 22.6 per image; each person has a head box, a visible-region box and a full-body box; human-like objects such as statues get a special label and are ignored in evaluation — [CrowdHuman](https://arxiv.org/abs/1805.00123), [full text](https://ar5iv.labs.arxiv.org/html/1805.00123)
- CrowdHuman baselines (validation set): visible body FPN AP 85.60 / mMR 55.94 / recall 91.51, RetinaNet AP 77.19 / mMR 65.47; full body FPN AP 84.95 / mMR 50.42, RetinaNet AP 80.83 / mMR 63.33; head FPN AP 77.95 — [CrowdHuman full text](https://ar5iv.labs.arxiv.org/html/1805.00123)
- CityPersons (2017, CVPR) draws full-body boxes with a fixed 0.41 width / height ratio (as described by the CrowdHuman authors) and reports gains "especially for more difficult cases (heavy occlusion and small scale)" with "higher localization quality" from better training data — [CityPersons](https://arxiv.org/abs/1702.05693), [CrowdHuman full text](https://ar5iv.labs.arxiv.org/html/1805.00123)
- Occlusion-aware R-CNN (2018, ECCV): part-based pooling that brings "the prior structure information of human body with visibility prediction" into the network, plus a loss that pulls proposals tight to their person — [OR-CNN](https://arxiv.org/abs/1807.08407)
- Mask-Guided Attention Network (2019, ICCV): attention supervised by the visible-region box; +9.5 points log-average miss rate on the heavily occluded CityPersons subset, +5.0 on Caltech heavy occlusion — [MGAN](https://arxiv.org/abs/1910.06160)
- Paired-Box Model (2020, CVPR): predict the full and the visible box of a pedestrian together as one sample unit; use the less occluded visible parts for NMS; better results "on both full and visible pedestrian detection tasks" on CrowdHuman and CityPersons — [NMS by Representative Region](https://arxiv.org/abs/2003.12729)
- V2F-Net (2021): split the job into visible-region detection, then full-body estimation, with per-part visibility supervision; +5.85 AP on CrowdHuman and +2.24 MR-2 on CityPersons over an FPN baseline, on one-stage and two-stage detectors — [V2F-Net](https://arxiv.org/abs/2104.03106)
- People who overlap each other: predicting several instances per proposal gives +4.9 AP on CrowdHuman (2020, CVPR); pairing head and body anchors gives 51.79 MR on CrowdHuman, 3.57 better than baseline (2019) — [CrowdDet](https://arxiv.org/abs/2003.09163), [Double Anchor R-CNN](https://arxiv.org/abs/1909.09998)
- PedHunter (2019; AAAI 2020) adds a mask-guided module for occlusion robustness and releases SUR-PED, a surveillance set with over 162K labelled instances in 10K images — [PedHunter](https://arxiv.org/abs/1909.06826)
- Error analysis of top pedestrian detectors (2016): localisation errors and background-versus-person confusion are the two main error sources; training annotation noise matters, and detectors "improve even with a small portion of sanitized training data" — [How Far are We from Solving Pedestrian Detection?](https://arxiv.org/abs/1602.01237)
- WiderPerson (2019): 13,382 images, 399,786 annotations in five types; the failure analysis concludes that "the classification ability of pedestrian detector needs to be improved to reduce false alarm and miss detection rates" — [WiderPerson](https://arxiv.org/abs/1909.12118)
- Pedestrian detectors generalise poorly across datasets; diverse web-crawled data is an effective pre-training source (2020; CVPR 2021) — [Generalizable Pedestrian Detection](https://arxiv.org/abs/2003.08799)

### Inferences
- Geometry: if the lower half of a figure is hidden and the network outputs the full-body box at the right width, IoU with the visible box is exactly 0.50; hide more than half and the report fails however well the full body was guessed. Any amodal habit in the detector or refiner (learned from full-body data such as COCO / CityPersons / external person sets) is therefore directly harmful under a visible-box rule.
- Train both detector and refiner on visible-pixel boxes only (the simulator can supply exact ones), and consider the paired-output idea in reverse: output visible box + full box + a visibility ratio. The ratio is a ready-made "wait" signal (report when most of the body is visible) and the full box helps keep identity stable while the visible box shrinks and grows behind panel tables.
- External full-body datasets should be used for pre-training only, followed by fine-tuning on visible boxes; CrowdHuman's visible-region boxes are the one large public source with the right box definition (not aerial).
- Two overlapping people are a separate failure: a merged box over both fails for both. Head-anchored or multi-instance predictions (Double Anchor, CrowdDet) target this but cost more than the budget likely allows; a simpler check is to refuse to report a box whose refiner crop contains a second detection.

### Gaps
- No paper was found that reports IoU statistics of predicted visible boxes (for example the share above 0.5 by occlusion level or by height in pixels); results are AP / miss-rate only.
- (Recalled, not checked) Bi-box regression (ECCV 2018) trains two branches, one for the full body and one for the visible part; its visible-box numbers were not retrieved.
- No visible-box benchmark for aerial / drone views was found.

## 4. Small-object recipes that improve box IoU, not only recall

### Takeaway
For tiny objects the published gains come mainly from label assignment (which anchors count as positive) and from showing the object at more pixels (slicing, zoom crops, a high-resolution head); the many IoU-loss variants give about one point or less and were not tested on tiny boxes. More pixels on target is the most reliable way to tighter boxes.

### Cited Findings
- Normalized Wasserstein Distance (2021): model boxes as 2-D Gaussians and replace IoU in assignment, NMS and loss. On AI-TOD (mean object size 12.8 px), Faster R-CNN baseline 11.1 AP: NWD in assignment +6.2 (RPN) / +3.2 (R-CNN), in the loss +1.0 / +1.3, in NMS +0.8 / -0.3. Final: Faster R-CNN 11.1 -> 17.8 AP and AP75 7.6 -> 11.0; RetinaNet 4.7 -> 9.2; ATSS only 12.8 -> 13.5 with AP75 8.5 -> 8.6 — [NWD](https://arxiv.org/abs/2110.13389), [full text](https://ar5iv.labs.arxiv.org/html/2110.13389)
- RFLA (2022, ECCV): assign labels by a Gaussian receptive-field distance instead of IoU or centre sampling, which "are skewed to large objects"; +4.0 AP on AI-TOD over the previous best — [RFLA](https://arxiv.org/abs/2208.08738)
- Similarity Distance label assignment (2024): adaptive replacement for IoU in assignment and NMS; +1.8 AP and +4.1 AP on "very tiny" objects on AI-TOD over the previous best — [SimD](https://arxiv.org/abs/2407.02394)
- SAHI slicing (2022, ICIP): run the detector on overlapping slices and merge; +6.8 / +5.1 / +5.3 AP for FCOS / VFNet / TOOD on VisDrone and xView with no retraining; with slicing-aided fine-tuning the total gain is +12.7 / +13.4 / +14.5 AP — [SAHI](https://arxiv.org/abs/2202.06934)
- Cascaded zoom-in (2023): the detector itself proposes dense crops that are re-detected at higher resolution; more than +3 mAP on small objects on VisDrone over uniform cropping — [CZ Det](https://arxiv.org/abs/2303.08747)
- QueryDet (2021; CVPR 2022): add a high-resolution head but compute it only where coarse levels predict small objects; +1.0 mAP and +2.0 mAP-small on COCO, and high-resolution inference 3.0x faster on average (2.3x on VisDrone) — [QueryDet](https://arxiv.org/abs/2103.09136)
- TPH-YOLOv5 (2021): one more prediction head for tiny objects plus attention, multi-scale testing and an extra classifier; about +7 AP over YOLOv5 on VisDrone — [TPH-YOLOv5](https://arxiv.org/abs/2108.11539)
- Scale Match (2019; WACV 2020): rescale the pre-training set so its object sizes match the tiny-person target set; "significant performance gain" on TinyPerson — [Scale Match](https://arxiv.org/abs/1912.10664)
- Box-loss variants, evidence as stated by the authors: Wise-IoU (2023) AP75 53.03 -> 54.50 on COCO with YOLOv7; Focal-EIoU (2021) better "convergence speed and the localization accuracy"; SIoU (2022) faster training and better accuracy; MPDIoU (2023) outperforms existing losses on VOC / COCO with YOLOv7; Inner-IoU (2023) "further enhancement" via scaled auxiliary boxes; Alpha-IoU (2021, NeurIPS) lets the user push for high-IoU accuracy by raising one exponent and is "more robust to small datasets and noisy bboxes" — [Wise-IoU](https://arxiv.org/abs/2301.10051), [Focal-EIoU](https://arxiv.org/abs/2101.08158), [SIoU](https://arxiv.org/abs/2205.12740), [MPDIoU](https://arxiv.org/abs/2307.07662), [Inner-IoU](https://arxiv.org/abs/2311.02877), [Alpha-IoU](https://arxiv.org/abs/2110.13675)
- Coordinate classification beats heatmaps most at low input resolution (2021; ECCV 2022) — [SimCC](https://arxiv.org/abs/2107.03332)

### Inferences
- NWD's own ablation says its value is in label assignment for anchor-based detectors; on ATSS (adaptive assignment, close to what NanoDet / YOLO-style small detectors use) it adds only +0.7 AP and nothing at AP75. Do not expect an NWD loss to tighten boxes on a modern anchor-free small detector.
- The loss variants each report roughly one point at AP75 on COCO-size objects; none of the abstracts gives tiny-object evidence. Treat a loss swap as a low-cost, low-expectation experiment; Alpha-IoU is the one whose stated purpose (emphasis on high-IoU boxes) matches the goal.
- Pixels on target is the lever with the largest published effect: slicing, zoom crops, or simply the zoom camera. Under the limits, slicing cost is (number of slices) x (detector time); NanoDet-class detectors run in roughly 10 ms per 416 crop on a 6-core desktop CPU, so on 2 cores a handful of slices per frame is plausible but must be measured.
- The existing crop refiner is already a "zoom-crop second look". Its input scale should make small figures large: upsample the crop so a 15 px figure fills most of the 96 px window (the Scale Match argument: train and test at the same apparent size).
- A full high-resolution (stride 4) head over the whole frame is expensive on CPU; QueryDet's saving relies on sparse convolution, which ONNX runtime does not offer directly, so the practical form is "coarse detect, then crop and refine", which is what the pipeline already does.

### Gaps
- SAFit and DotD (named in the brief) were not retrieved; no checked facts for them. The SimD paper above is a different 2024 tiny-object assignment method.
- No source isolates IoU quality (for example AP75 or mean IoU of matched boxes) for people 15-50 px tall under any of these recipes; AI-TOD and VisDrone results are overall AP.
- No evidence was found for super-resolution networks improving box IoU within a CPU budget; not researched further.

## 5. Decoys and hard negatives: real people versus person-like objects

### Takeaway
Published work on telling people from mannequins, scarecrows or statues is thin: one small dataset with an explicit "person-like" class, benchmark conventions that label such objects and ignore them, and a stereo method for flat fakes. The usable ingredients are (1) train on decoys as an explicit labelled class or hard negative, (2) use change over time, since a decoy never walks or changes pose, and (3) a separate verification step on a larger view with an open-set safeguard.

### Cited Findings
- A dataset built for exactly this problem: "Addressing the False Positives in Pedestrian Detection" (Karthika and Chandran, 2020): 1,339 images (944 / 160 / 235 train / val / test), 1,626 person and 1,368 person-like objects; "person-like objects ... are statues, mannequins, scarecrows, and robots"; with an SSD detector the authors report it can "significantly reduce the false positives during detection" compared with standard person datasets (no numbers on the summary page) — [Dataset Ninja summary](https://datasetninja.com/pedestrian-detection)
- Benchmarks treat person-like objects as a known confuser: CrowdHuman gives human-like objects such as statues a specific label and ignores them in evaluation (2018) — [CrowdHuman full text](https://ar5iv.labs.arxiv.org/html/1805.00123)
- Mannequins are close enough to people that an agricultural obstacle dataset uses "mannequin dolls" alongside humans as obstacles (FieldSAFE, 2017; stereo, thermal, lidar, radar) — [FieldSAFE](https://arxiv.org/abs/1709.03526)
- Detectors trained on natural photos fail on artificial humans: "Artificial humans, such as those in sculptures, paintings, and cartoons, are commonly neglected, making existing models fail in these scenarios"; Human-Art (2023, CVPR) has 50K images and over 123K person instances across 5 natural and 15 artificial scenarios with boxes and keypoints — [Human-Art](https://arxiv.org/abs/2303.02760)
- Real versus "pseudo pedestrians" with geometry (2022): detect in both views of a stereo camera, match feature points, compute 3-D coordinates, fit a plane with RANSAC and classify with an SVM; "significantly outperforms other existing pedestrian detection algorithms in terms of accuracy and precision" on a set with real and pseudo pedestrians — [Song et al., Entropy 2022](https://doi.org/10.3390/e24081091)
- Face anti-spoofing lessons: plain live / fake binary training generalises poorly; supervising with auxiliary signals (face depth map and a pulse signal over time) gave the best intra- and cross-database results (2018, CVPR). Central-difference convolutions that emphasise fine local gradients reached 0.2 % ACER on OULU-NPU protocol 1 and 6.5 % HTER cross-dataset (2020, CVPR) — [Liu et al.](https://arxiv.org/abs/1803.11097), [CDCN](https://arxiv.org/abs/2003.04092)
- Open-set / out-of-distribution rejection for a classifier:
  - ODIN (2017): temperature scaling + small input perturbation; false-positive rate at 95 % true-positive rate 34.7 % -> 4.3 % (DenseNet, CIFAR-10) — [ODIN](https://arxiv.org/abs/1706.02690)
  - Outlier Exposure (2018; ICLR 2019): train with an auxiliary set of outliers; "significantly improves detection performance" — [Outlier Exposure](https://arxiv.org/abs/1812.04606)
  - Energy score (2020, NeurIPS): works on any trained classifier with no retraining; average FPR at 95 % TPR reduced "by 18.03%" vs softmax confidence (CIFAR-10 WideResNet) — [Energy-based OOD](https://arxiv.org/abs/2010.03759)
  - VOS (2022, ICLR): synthesise virtual outliers in feature space during detector training; FPR95 reduced "by up to 9.36%" on object detectors — [VOS](https://arxiv.org/abs/2202.01197)
  - Nearest-neighbour distance in feature space (2022, ICML): FPR95 reduced "by 24.77%" vs a Mahalanobis-distance baseline on ImageNet-1k; ViM (2022, CVPR): 90.91 % average AUROC on four hard benchmarks — [kNN OOD](https://arxiv.org/abs/2204.06507), [ViM](https://arxiv.org/abs/2203.10807)
- Hard-negative training: online hard example mining gives "consistent and significant boosts", more so on larger and harder data (2016); focal loss stops "the vast number of easy negatives from overwhelming the detector" (2017) — [OHEM](https://arxiv.org/abs/1604.03540), [Focal loss](https://arxiv.org/abs/1708.02002)
- Pose on CPU, for articulated-motion cues: RTMPose-m reaches 75.8 % COCO AP at 90+ FPS on an Intel i7-11700 CPU; RTMPose-s 72.2 % AP at 70+ FPS on a Snapdragon 865 phone chip (2023) — [RTMPose](https://arxiv.org/abs/2303.07399)
- Pedestrian error analysis points at the classifier, not the box, for false alarms (2019) — [WiderPerson](https://arxiv.org/abs/1909.12118)

### Inferences
- Because the decoys come from a simulator, the strongest option is plain supervised learning with a third class: collect every decoy type the simulator can place, at every size, angle and lighting, and train both the detector (decoy as its own class, so its features are pushed away from "person" rather than lumped with background) and a crop-level verifier. This follows the person-like-class dataset and the Outlier Exposure result; the published evidence for the benefit is qualitative only.
- Change over time is the cue static decoys cannot fake: after motion compensation, a real person usually translates over the ground and changes limb pose; a scarecrow or mannequin keeps the same ground position and silhouette. Cheap tests: ground-position displacement of the track over several seconds; variance of the crop's silhouette / embedding over frames. A person standing still defeats this, so it should raise or lower confidence, not decide alone.
- Because decoys are static, remember them: once a ground location has been judged a decoy with high confidence, suppress reports there for the rest of the flight.
- The face anti-spoofing lesson (binary labels overfit; auxiliary dense supervision generalises) suggests giving the verifier an auxiliary target such as a body-part mask or keypoints, so it must find human structure and not a texture shortcut. Pulse and depth cues do not transfer to 15-150 px figures from a single colour camera.
- Stereo plane-fitting only rejects FLAT fakes (posters, boards); a mannequin or scarecrow is three-dimensional, and the drone has one camera per band, so this method has little to offer here beyond motion parallax for flat cut-outs.
- Add an open-set safeguard to the verifier for decoy types never seen in training: the energy score costs nothing; nearest-neighbour distance to stored "real person" embeddings costs a small matrix product. Report only when class = person AND the crop looks in-distribution.
- Resolution matters: at 15-30 px a mannequin and a person are probably not separable by appearance; route the decision through the zoom camera or wait until the figure is larger (ties into section 6).
- A pose network on CPU is affordable (RTMPose-s class), but keypoints on figures under about 40 px are unlikely to be reliable; pose-change cues are realistic only on zoom-camera crops.

### Gaps
- No paper was found on separating people from scarecrows / mannequins in aerial or drone imagery, and none with accuracy figures by figure size.
- The numeric results of the person-like-objects paper were not available on the summary page; the original paper was not opened.
- (Recalled, not checked) EuroCity Persons, CityPersons and WiderPerson annotate posters, statues, mannequins or reflections as ignore regions / "fake humans"; the abstracts ([EuroCity Persons](https://arxiv.org/abs/1805.07193), [WiderPerson](https://arxiv.org/abs/1909.12118)) do not state this.
- No published full-body "liveness" method for small figures was found; face anti-spoofing transfer is an untested analogy.
- No evidence was found on how often small detectors fire on person-like objects versus real people at matched size.

## 6. "Wait for a better frame": choosing which frame of a track to report

### Takeaway
There is no established method for choosing the best frame to report a person BOX; the closest evidence is best-shot selection in face recognition and surveillance, where a learned or model-derived per-frame quality score consistently beats hand-picked rules, and selective prediction, which turns a confidence score into a "report or abstain" rule with a controlled error rate. A per-frame quality score built from the signals in sections 1-3 and thresholded on held-out data is the natural design.

### Cited Findings
- Quality Aware Network (2017, CVPR): a branch learns a quality score per frame, trained end-to-end with only set-level identity labels, and weights frames by it; gains on both face verification and person re-identification — [QAN](https://arxiv.org/abs/1704.03373)
- FaceQnet (2019): a network trained to predict a quality score whose predictions are "highly correlated with the face recognition accuracy" of an independent commercial system — [FaceQnet](https://arxiv.org/abs/1904.01740)
- SER-FIQ (2020, CVPR): quality needs no labels; pass the image through random sub-networks (dropout) of the deployed model and measure how much the output varies; stable output = high quality; it "outperforms all baseline approaches by a large margin" and "can be modified to other tasks beyond face recognition" — [SER-FIQ](https://arxiv.org/abs/2003.09373)
- MagFace (2021, CVPR): train so that the feature magnitude itself measures sample quality, at no extra inference cost — [MagFace](https://arxiv.org/abs/2103.06627)
- CR-FIQA (2021; CVPR 2023): learn to predict how classifiable a sample is relative to its class centre and the nearest wrong class; best across eight benchmarks and four recognition models — [CR-FIQA](https://arxiv.org/abs/2112.06592)
- Surveillance practice (patents): score each frame of a tracked object with additive terms minus an occlusion term (BV = S + F - B - O) and keep the highest; or rank all frames of a track by an evaluation value and keep the top N; or a cheap first filter (size, frontal pose) before a costlier second one — [US 10515471](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10515471), [US 10515457](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10515457), [US 10706502](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10706502)
- Selective classification (2017, NeurIPS): given a confidence score and a held-out set, choose the rejection threshold so that the error rate on accepted cases is below a target with high probability; e.g. 2 % top-5 ImageNet error guaranteed with 99.9 % probability at almost 60 % coverage — [Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500)
- Evidence that scores from nearby frames carry information: boosting weak detections with strong ones from neighbouring frames improves video detection (2016) — [Seq-NMS](https://arxiv.org/abs/1602.08465)
- Box quality signals available per frame: predicted IoU (r = 0.617 with true IoU), edge-distribution sharpness (r = 0.660), box stability under perturbation — [IoU-Net](https://ar5iv.labs.arxiv.org/html/1807.11590), [GFLv2](https://ar5iv.labs.arxiv.org/html/2011.12885), [BoS](https://arxiv.org/abs/2403.13803)

### Inferences
- Because a bad report costs twice (false alarm plus the person is usually lost), the rule should be precision-first: fit, on held-out flights, the threshold on a calibrated P(IoU >= 0.5 and real person) that keeps the accepted-report error under a chosen target (the selective-classification recipe), and accept a later or slightly lower report rate.
- Candidate inputs to the per-frame quality score, all nearly free: predicted IoU from the refiner; sharpness of its edge distributions; agreement of the refiner across jittered crops (the SER-FIQ / BoS idea applied to boxes); figure height in pixels; predicted visible fraction; distance of the box from the frame edge (cut-off figures); a second detection inside the crop (two people merged); track age and box-size stability after motion compensation; verifier person-versus-decoy margin.
- Learned quality beat hand-set rules in the face literature (QAN, CR-FIQA versus size / pose heuristics); the same is likely here, and labels are free because the simulator knows the true IoU of every candidate report. A small gradient-boosted model or a 2-layer network over the inputs above, calibrated with isotonic regression, is enough.
- "Wait" has a cost the face literature does not have: the person may leave view or become hidden. The quality model can be extended to predict "will a better frame come within N seconds?" from track state (approaching / receding, about to pass behind a panel table), or the drone can act to create the better frame (zoom camera, closer pass). A simple deadline rule (report the best frame seen so far when the track is about to be lost, only if above a lower threshold) is the usual surveillance compromise ("best shot so far" stored per identity).
- Top-N best shots per track (patent practice) suggests keeping the few highest-quality candidate frames per person and reporting the best one once it clears the threshold, rather than deciding frame by frame.

### Gaps
- No academic study was found on choosing the frame at which to report a detection box (as opposed to choosing frames for face or person recognition); the transfer is by analogy.
- The patents were read only through search summaries; their formulas were not checked against the full documents.
- No evidence was found on the trade-off between waiting time and lost tracks for aerial person detection; this has to be measured in the simulator.
- Active-perception / next-best-view literature for drones was not searched.

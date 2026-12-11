# Training recipes for tiny CPU person detectors and close-up classifiers trained mainly on simulator renders

Scope and conventions. Web sources were read on 2026-12-10. Items already covered in earlier notes are only cross-referenced here, not repeated: occlusion copy-paste, random erasing, stooping-pose rendering (SynPoseDiv, Archangel poses) and the far-strip detector. INT8, pruning, P2 and SAHI basics are in `/root/swarm_dev/research_notes/Moonlit night crew mistake fixes/cpu_speed_small_models.md`. Licences of tiny detectors and datasets are in `/root/swarm_dev/research_notes/Daytime patrol mistake reduction/daytime_datasets_and_licences.md` and `/root/swarm_dev/research_notes/Night group tracking datasets and papers/crowded_small_person_detection.md`.

Labels used in this file:
- "[snippet]" means the fact comes only from a search-result summary and was not checked against the paper.
- "(derived)" means I computed the number from cited figures.
- "(inference)" means it is my own reasoning, not a measurement.

Project context, read from the project memory notes on 2026-12-10:
- The shipped wide, zoom and night detectors are small CenterNet-style ONNX nets trained with `train_gpu.py --mode wide|zoom` ([sentinel-dev-pipeline.md](/root/.claude/projects/-workspace/memory/sentinel-dev-pipeline.md)).
- Pre-training on real thermal data and then fine-tuning on renders gave +1-2 points at report sizes. Mixing 15% real crops into render training was worse at every size ([sentinel-external-data-1207.md](/root/.claude/projects/-workspace/memory/sentinel-external-data-1207.md)).
- Earlier detector gains often failed to carry over into patrol scores. The v244 pair detector produced 2x false boxes in flight ([sentinel-pair-detector-1209.md](/root/.claude/projects/-workspace/memory/sentinel-pair-detector-1209.md)).

---

## 1. Data recipes from synthetic renders: randomization vs realism (sim-to-sim), image counts, class/pose balance, hard negatives, curriculum, visible-box vs full-box labels

### Takeaway
- **Match the target distribution.** Every measured comparison favours training data whose context matches the test distribution over uniform randomization. Structured DR beat uniform DR by about 2x AP on KITTI-hard at equal size (52.2 vs 24.0). When train and test come from the same simulator there is no reality gap to bridge, so the best recipe is to sample from the simulator's own scene generator and oversample the hard cases.
- **Image counts plateau early.** Plain DR plateaus at about 10K images with pretrained weights and about 50K from scratch. Structured DR plateaus at 10-25K. Person pre-training gains plateau at 49K-245K images.
- **Hard negatives help.** OHEM and 0-10% pure background images are the documented, cheap ways to cut false boxes.
- **Use the judge's own box convention.** Visible-box detection is as good as full-box detection at IoU ≤ 0.4, but worse at IoU 0.5 (MR⁻² 53.75 vs 49.18). Visible boxes are harder to localize tightly. So the label convention must exactly equal the judge's visible-pixel box, and box quality needs its own fix (Section 2).

### Cited Findings

#### Domain randomization vs context-matched or realistic data
- **Tremblay et al. 2018 (uniform DR, cars, KITTI AP@0.5, no real training data).**
  - DR vs Virtual KITTI: Faster R-CNN 78.1 vs 79.7; R-FCN 71.5 vs 64.6; SSD 46.3 vs 36.1.
  - So DR roughly matched a hand-built photoreal set and beat it on the smaller/lighter detectors. — [arXiv 1804.06516](https://ar5iv.labs.arxiv.org/html/1804.06516)
- **Tremblay et al., ablation (Faster R-CNN, 50K images, baseline AP 73.7).**
  - No light augmentation 73.6; fixed light 67.6; no texture 69.0; 4K instead of 8K textures 71.5; no data augmentation 72.0.
  - Removing "flying distractors" (random clutter objects) cost 1.1 AP.
  - Lighting and texture variety matter most. — [arXiv 1804.06516](https://ar5iv.labs.arxiv.org/html/1804.06516)
- **Tremblay et al., pre-training and freezing.**
  - COCO weights only: 56.1. COCO + VKITTI: 79.7. COCO + DR: 83.7.
  - Freezing ImageNet-pretrained early layers hurt: Faster R-CNN 66.4 frozen vs 78.1 full; R-FCN 69.4 vs 71.5. "As much as 13.5%."
  - With all 6,000 real images for fine-tuning, DR reached 98.5 AP: +1.6 over VKITTI fine-tune and +2.1 over real-only. — [arXiv 1804.06516](https://ar5iv.labs.arxiv.org/html/1804.06516)
- **Structured Domain Randomization (Prakash et al.; KITTI AP@0.7 easy/moderate/hard; no real training data).**

  | Training data | Size | Easy | Moderate | Hard |
  |---|---|---|---|---|
  | VKITTI clones | 2.2k | 49.6 | 44.8 | 33.6 |
  | VKITTI | 21k | 70.3 | 53.6 | 39.9 |
  | GTA-based Sim | 200k | 68.0 | 52.6 | 42.1 |
  | Uniform DR | 25k | 56.7 | 38.8 | 24.0 |
  | **SDR** (objects placed in a plausible scene context) | 25k | **77.3** | **65.6** | **52.2** |

  - Scene-type ablation: urban only 51.9, suburban 47.7, rural 46.0.
  - "Random saturation" was the single most important augmentation (no number given in the text). — [arXiv 1810.10093](https://ar5iv.labs.arxiv.org/html/1810.10093)
- **Realism vs randomization in general.** An industrial study notes "there is still no consensus on the best way to generate training images for object detection tasks" [snippet]. — [Eversberg & Lambrecht 2021, PMC8659618](https://pmc.ncbi.nlm.nih.gov/articles/PMC8659618)

#### How many rendered images
- **Tremblay (uniform DR):** performance "saturates after only about 10K of training images" with pretrained weights, and "after about 50K without pretraining". Pretraining still helped "even up to 1M images". — [arXiv 1804.06516](https://ar5iv.labs.arxiv.org/html/1804.06516)
- **SDR, KITTI-hard AP by synthetic set size:**

  | Size | 1k | 2.2k | 10k | 25k | 50k | 100k |
  |---|---|---|---|---|---|---|
  | DR | 20.6 | 22.1 | 23.2 | 24.0 | 25.8 | 25.6 |
  | SDR | 43.7 | 46.0 | 51.9 | 52.5 | 51.1 | 51.6 |

  — [arXiv 1810.10093](https://ar5iv.labs.arxiv.org/html/1810.10093)
- **PeopleSansPeople (persons, COCO person val, bbox AP).** Synthetic pre-training followed by real fine-tuning, by synthetic set size:

  | Real images | 4.9K synth | 49K synth | 245K synth | 490K synth |
  |---|---|---|---|---|
  | 641 | 30.32 | 39.65 | 42.58 | 41.24 ± 2.07 |
  | 6,411 | 42.83 | 48.46 | 49.04 | 48.97 |
  | 64,115 | 56.65 | 57.24 | 57.31 | 57.44 |

  - Gains flatten after about 49K images, and 490K was not reliably better than 245K.
  - Results "vary with the data-generation seed". — [arXiv 2112.09290](https://ar5iv.labs.arxiv.org/html/2112.09290)
- **PeopleSansPeople, synthetic vs scratch vs ImageNet init (bbox AP).**
  - 641 real images: scratch 13.82, ImageNet 27.61, synthetic-pretrained 42.58 (+14.97 over ImageNet).
  - 6,411: 37.82 / 42.53 / 49.04.
  - 32,057: 52.15 / 52.75 / 55.04.
  - 64,115 (full COCO person): 56.73 / 56.09 / 57.44 (+1.35 over ImageNet).
  - Synthetic-only training, evaluated on real images (the sim-to-real gap): only 4.3-7.6 AP. — [arXiv 2112.09290](https://ar5iv.labs.arxiv.org/html/2112.09290)
- **Practitioner rule of thumb (Ultralytics YOLOv5 docs):**
  - "≥ 1500 images per class recommended" and "≥ 10000 instances (labeled objects) per class recommended".
  - Data "must be representative of deployed environment".
  - "All instances of all classes in all images must be labeled. Partial labeling will not work."
  - "Labels must closely enclose each object."
  - Train at "native or higher resolution" for small objects.
  - Start at 300 epochs. Use the largest batch the hardware allows, because small batches give poor batch-norm statistics. — [Ultralytics tips](https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results/)

#### Class and pose balance in the generator
- **PeopleSansPeople randomization ranges** (a template for what to vary):
  - human placement, scale [0.5, 3] and Y-rotation [0, 360];
  - occluder/background placement, scale [1, 12] and rotation;
  - sun hour/day/latitude; light intensity [5000, 50000], colour, and on/off with p = 0.8;
  - camera FOV [5, 50] and position/rotation jitter;
  - vignette, exposure, white balance, depth of field, contrast and saturation ±30, hue ±180;
  - clothing hue [0, 360].
- **PeopleSansPeople scale:** 490K images with 3.07M instances (about 6.3 per image), 28 human models, 39 Mixamo animation clips, 1,600 background textures and 21,952 clothing textures. — [arXiv 2112.09290](https://ar5iv.labs.arxiv.org/html/2112.09290)
- **Archangel-Synthetic** renders 8 characters × 3 poses (stand, squat, prone) over a grid of UAV altitudes and circle radii, with camera metadata per image; 4.4M images [snippet]. — [arXiv 2209.00128](https://arxiv.org/abs/2209.00128v2)
- I found no paper that measures the effect of pose-class *balance* ratios (for example, % prone vs % standing) on detector recall. Pose *diversity* work (SynPoseDiv) was covered in the earlier round.

#### Hard-negative mining and false boxes
- **OHEM (online hard example mining; Fast R-CNN, VGG16).**
  - VOC07 67.2 → 69.9 mAP; VOC07++12 70.0 → 74.6; COCO test-dev AP 19.7 → 22.6 (AP50 35.9 → 42.5).
  - OHEM "does not need a fg-bg ratio for data balancing". In the standard setup, removing the hand-tuned 1:3 fg:bg ratio costs about 3 mAP.
  - Cost: about 1 GB more GPU memory, and slower iterations. — [arXiv 1604.03540](https://ar5iv.labs.arxiv.org/html/1604.03540)
- **Background-only images:** "We recommend about 0-10% background images to help reduce FPs" (no labels needed). — [Ultralytics tips](https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results/)
- **Distractors in renders:** removing random "flying distractor" objects cost 1.1 AP in Tremblay's DR ablation. — [arXiv 1804.06516](https://ar5iv.labs.arxiv.org/html/1804.06516)
- **Focal-loss-family detectors and OHEM:** dense detectors (GFL, VFL, NanoDet, PicoDet) already down-weight easy negatives through their loss (Section 2). OHEM-style sampling is mainly a two-stage / RoI-classifier tool. This is relevant to the close-up classifier.

#### Curriculum and progressive mixing of synthetic data
- **Progressive Transformation Learning (PTL; aerial human detection; real VisDrone / Okutama / ICG plus virtual Archangel-Synthetic, 17.6K-image subset).**
  - Method: each iteration adds 100 virtual images, sampled with weights that favour the smallest domain gap. Early iterations pick close-camera views; later ones spread to wider altitudes and radii.
  - AP@0.5 with 20 real images, baseline → PTL (5th iteration):
    - VisDrone 3.74 → 6.83;
    - Okutama 41.61 → 52.89;
    - ICG 49.35 → 69.11.
  - **Naively merging all virtual images hurt** (Okutama 20-shot 41.61 → 34.26; VisDrone 50-shot 6.42 → 5.18). Pretrain-then-finetune gave "only marginal gains".
  - Adding too many images per iteration lowered VisDrone accuracy, and the paper warns of a point "beyond which the accuracy may decrease". — [arXiv 2211.01778](https://ar5iv.labs.arxiv.org/html/2211.01778)

#### Label convention for partly visible people: visible-box vs full-box
- **V2F-Net, Table 1 (crowd pedestrian data; dataset not named in the caption).**

  | Matching IoU | Full-box AP | Full-box MR⁻² | Visible-box AP | Visible-box MR⁻² |
  |---|---|---|---|---|
  | 0.5 | 85.18 | 49.18 | 85.01 | 53.75 |
  | 0.4 | 88.68 | 44.23 | 88.85 | 47.38 |
  | 0.3 | 90.76 | 41.89 | 91.39 | 41.22 |
  | 0.1 | 93.82 | 35.85 | 94.86 | 29.23 |

  - Visible boxes are found as often as full boxes but are localized less precisely.
  - The paper's reasons: visible boxes have "a wider range of aspect ratios", which gives larger regression-offset variance, and they "are usually smaller", so a small pixel error costs more IoU. — [arXiv 2104.03106](https://ar5iv.arxiv.org/html/2104.03106)
- **Using visible boxes in NMS and training.**
  - V2F-Net runs NMS on visible-box IoU, because "BBoxes locating different pedestrians usually have low IoU between their visible regions, even if the IoU between the two full boxes is large". — [arXiv 2104.03106](https://ar5iv.arxiv.org/html/2104.03106)
  - A visible-ratio-weighted IoU drops proposals that mostly cover the occluder from the positive set: IoU_vis = IoU · f(|RoI ∩ V| / |V|) [snippet]. — [arXiv 2003.12729](https://arxiv.org/pdf/2003.12729)
  - SADet defines visible ratio = area(B_vis) / area(B_full) and uses a 0.5 threshold [snippet]. — [arXiv 2007.13119](https://arxiv.org/pdf/2007.13119)
- **Benchmarks disagree on how they define partial occlusion** [snippet]. — [search summary, arXiv 1911.11449](https://arxiv.org/pdf/1911.11449v1.pdf)

### Inferences
- **Sim-to-sim recipe (inference from SDR > DR, PTL's "naive merge hurts" and the project's "real crops hurt").**
  - When test frames come from the same renderer, training frames should be drawn from the simulator's own world generator, with its real assets, lighting, sun/moon, camera heights and tilts.
  - Uniform randomization beyond the test range spends a tiny net's capacity on appearances it will never meet. Keep only mild photometric jitter (saturation, exposure, hue) as regularisation.
  - Then **oversample the failure strata** at a fixed share. Examples: 20-30% of positives stooping under table edges, frozen or lying flat, or 30-70% hidden behind panels or posts (shares are illustrative, inference). Use the simulator's per-instance visibility fraction to stratify.
- **Count target (derived from the plateaus above).**
  - About 10-50K frames per detector is where the published curves flatten.
  - Treat each weak sub-population (stoop, prone, panel-occluded, legs-hidden) as its own "class" for the ≥ 10,000-instances rule. That is about 10K instances each, cheap with unlimited renders.
  - Beyond that, more renders help less than better sampling.
- **False boxes: two loops (inference).**
  - (a) Add 5-10% person-free frames from the same maps, including frames that contain the simulator's decoys, shadows, posts and panels.
  - (b) Mine hard negatives from replayed flight logs: take every false box the current net produced, re-render that spot without people (or use the logged frame), and add it as a negative. This is the bootstrapping that OHEM automates online.
- **Curriculum (inference).** PTL's gain is about sim-to-real gap control, so its direct evidence does not transfer to sim-to-sim. A cheap analogue: fine-tune the current net on hard strata in a second stage at a lower learning rate. Mix in normal frames (for example 50/50) so recall on easy cases does not drop.
- **Visible-box labels (inference).**
  - The judge scores IoU against the *visible body*. So the training box must be the simulator's visible-pixel box, computed exactly as the judge computes it (same mask, same treatment of thin occluders and of legs seen through gaps).
  - If the "upper body only when legs are hidden" boxes are judged bad, the judge's visible region probably still contains leg pixels. Examples: legs seen between posts, through table gaps, or with a low visibility fraction. A model trained on a different convention (amodal, or "largest connected visible blob") then predicts the upper-body blob.
  - First check, offline: compute IoU between the current training labels and the judge's box on the same frames. Any frames below 0.9 point to a label-convention mismatch, not a capacity problem.
  - V2F-Net's numbers mean visible boxes will remain the hardest thing to get above IoU 0.5. Pair the label fix with a quality head (Section 2).

### Gaps
- No paper was found that measures sim-to-sim training (train and test from the same renderer) and compares randomization strength against matched sampling. Every DR/SDR result above is sim-to-real.
- No measured study of pose-balance ratios, or of curriculum ordering for purely synthetic training, was found.
- Prakash et al. give their context-component ablations only as a figure, with no numbers in the text.

---

## 2. Box quality: IoU-aware and quality-aware heads, localization uncertainty, refinement, and using a predicted IoU to gate reports

### Takeaway
- **Quality-aware heads are free at inference and add +0.6 to +2 AP.** QFL and GFL give +1.0 AP and +1.2 AP75 over ATSS. VFL gives +0.9 AP and +1.5 AP75 over focal loss. GFLv2's distribution-guided quality adds +0.9 AP and +1.5 AP75 on top of GFL.
- **They are the default in permissive tiny detectors:** NanoDet-Plus uses GFL, PP-PicoDet uses VFL.
- **Predicted localization quality tracks real IoU far better than the class score.** Pearson r was 0.617 vs 0.217 in IoU-Net, and 0.66 in GFLv2. That makes "predicted IoU ≥ τ" a sound gate for reporting or zooming.
- **The VFNet oracle shows the size of the prize.** Ranking boxes by their true IoU instead of the class score lifts AP from 39.2 to 74.7, so mis-ranking is the main box-quality loss.

### Cited Findings
- **GFL / QFL / DFL (ResNet-50, COCO minival).**
  - ATSS: no quality branch 38.0 AP / 40.7 AP75; centerness branch 39.2 / 42.2; IoU branch 39.6 / 43.0; **joint QFL 39.9 / 43.0**.
  - QFL on other detectors: RetinaNet 35.6 → 36.4; SSD512 29.4 → 30.2; FoveaBox 36.4 → 37.0 ("without any additional overhead for inference").
  - QFL β sweep: β = 0 37.6, β = 2 **39.9**, β = 4 38.2.
  - ATSS 39.2 / 57.4 / 42.2 (AP / AP50 / AP75) → +QFL 39.9 / 58.5 / 43.0 → +DFL 39.5 / 57.3 / 42.8 → **GFL 40.2 / 58.6 / 43.4**, all at 19.4 FPS.
  - The paper's motivation: quality and class scores are "trained independently but compositely utilized" at inference. QFL makes the class score itself the IoU estimate used for NMS ranking. — [arXiv 2006.04388](https://ar5iv.labs.arxiv.org/html/2006.04388)
- **VarifocalNet (IoU-aware classification score, IACS).**
  - Oracle (FCOS+ATSS, 39.2 AP): ground-truth centerness about 41.1; centerness replaced by the true IoU 43.5; **class score replaced by the true IoU 74.7**.
  - Loss comparison on ATSS: FL 39.3 / 42.5 (AP / AP75); GFL 39.8 / 43.2; **VFL 40.2 / 44.0**.
  - Component ablation: baseline 39.2 → +VFL 40.1 → +star-shaped deformable features 40.7 → +box refinement stage 41.6 AP (AP75 42.4 → 45.0). — [arXiv 2008.13367](https://ar5iv.labs.arxiv.org/html/2008.13367)
- **GFLv2 / DGQP (distribution-guided quality predictor).**
  - Input: top-4 values plus the mean of each side's learned box-edge distribution, 20 numbers in all. A sharp distribution means a confident edge.
  - On GFL (ResNet-50): 40.2 / 58.6 / 43.4 → **41.1 / 58.8 / 44.9** (AP / AP50 / AP75), 0 FPS cost, "thousands" of parameters.
  - Added to other detectors: RetinaNet +2.1, FCOS +2.1, ATSS +1.9 AP.
  - Pearson correlation of predicted quality with true IoU: FCOS 0.624, ATSS 0.631, GFLv1 0.634, **GFLv2 0.660**. The paper's "+0.26" is a decimal error for +0.026 (derived). — [arXiv 2011.12885](https://ar5iv.labs.arxiv.org/html/2011.12885)
- **IoU-Net.**
  - Correlation with IoU for boxes with IoU > 0.5: classification confidence r = **0.217**, predicted IoU r = **0.617**.
  - IoU-guided NMS (FPN): AP 36.4 → 37.3 and AP90 9.8 → 13.3, but AP50 58.0 → 56.0.
  - Gradient-based box refinement using the IoU predictor: FPN AP 36.4 → 38.0, AP80 31.2 → 34.3, AP90 9.8 → 14.6; Mask R-CNN AP90 10.9 → 16.4.
  - Overhead: 0.255 → 0.305 s per image on a TITAN X for the full IoU-Net. — [arXiv 1807.11590](https://ar5iv.labs.arxiv.org/html/1807.11590)
- **Tiny detectors that already ship these heads.**
  - NanoDet-Plus "uses Generalized Focal Loss for classification and regression" plus a dynamic soft label assigner. — [NanoDet README](https://github.com/RangiLyu/nanodet)
  - PP-PicoDet uses "SimOTA with VFL" (later a TAL/ETA head). — [PicoDet README](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.8/configs/picodet/README_en.md)

### Inferences
- **For the CenterNet-style nets (inference).** The cheapest transplant is QFL on the centre heatmap. During training, set the heatmap target at each positive peak to the IoU between that location's regressed box and the ground-truth visible box, instead of the Gaussian 1.0. Keep the Gaussian falloff for negatives. The peak score then means "probability × box quality", so one threshold removes both weak detections and bad boxes. Expected size is +0.7-1 AP and about +1 AP75 (from GFL/VFL on ATSS), with no inference cost.
- **Per-edge uncertainty for the "legs hidden" case (inference).**
  - Replace the 4-value box regression with DFL-style per-edge distributions (for example 8-16 bins per side).
  - When the bottom edge is ambiguous (legs behind a panel), its distribution becomes flat or bimodal. A DGQP-style 20-input MLP turns that into a quality score; GFLv2 measured r = 0.66 against true IoU.
  - The agent can then (a) not report the box, (b) report it only after a zoom look, or (c) use the second mode of the bottom-edge distribution as an alternative box.
- **Gate rule (inference).** Calibrate predicted IoU against true visible-box IoU on held-out renders by height bin. Pick τ so that reported boxes reach ≥ 0.5 true IoU with, for example, ≥ 95% precision. Do not reuse COCO-style score thresholds.
- **Refinement stage.** IoU-Net and VFNet show +0.9-1.6 AP from one refinement pass, largest at AP80-90. For the zoom (close-up) model, a second regression pass on the zoomed crop fits the CPU budget because it runs on 1-2 crops, not the full frame (inference).

### Gaps
- No quality-head result for tiny models (< 2M parameters) on small persons was found. All measured gains above are on ResNet-50/101 COCO models; NanoDet and PicoDet do not publish ablations with and without GFL/VFL.
- No paper was found that measures report gating by predicted IoU against a fixed "IoU ≥ 0.5 with the visible box" judge.

---

## 3. Small CPU detector architectures with permissive licences: COCO AP, size, CPU latency, licence

### Takeaway
At ~1-2.5M parameters, the permissively licensed options are:
- NanoDet-Plus-m: Apache-2.0; 27.0-30.4 COCO AP; 1.17M parameters; 1.2 MB INT8 or 2.3 MB FP16; 5-8 ms on an i7-8700 with OpenVINO.
- PP-PicoDet-XS/S: Apache-2.0 per the earlier note; 23.5-32.5 AP; 0.70-1.18M parameters; 3.9-6.6 ms on an i7-10750H.
- YOLOX-Nano: Apache-2.0; 25.8 AP; 0.91M parameters.
- DAMO-YOLO-Ns: 32.3 AP; 1.41M parameters; 4.08 ms CPU. Licence still unverified.

Ultralytics YOLOv5n/v8n/11n/26 are AGPL-3.0, and so are models trained with them, unless an enterprise licence is bought. All of these are 4-15x the COCO AP of a 0.24M FastestDet, and each fits the 1.4 MB slot only at about 1M parameters in FP16/INT8 storage.

### Cited Findings
- **NanoDet benchmark table** (COCO val mAP 0.5:0.95; CPU = i7-8700 with OpenVINO; ARM = Kirin 980 with ncnn). — [NanoDet README](https://github.com/RangiLyu/nanodet) (licence **Apache-2.0**)

  | Model | Input | mAP | CPU | ARM | FLOPs | Params | Size FP16 / INT8 |
  |---|---|---|---|---|---|---|---|
  | NanoDet-m | 320 | 20.6 | 4.98 ms | 10.23 ms | 0.72G | 0.95M | 1.8 MB / 980 KB |
  | NanoDet-Plus-m | 320 | 27.0 | 5.25 ms | 11.97 ms | 0.9G | 1.17M | 2.3 MB / 1.2 MB |
  | NanoDet-Plus-m | 416 | 30.4 | 8.32 ms | 19.77 ms | 1.52G | 1.17M | 2.3 MB / 1.2 MB |
  | NanoDet-Plus-m-1.5x | 320 | 29.9 | 7.21 ms | 15.90 ms | 1.75G | 2.44M | 4.7 MB / 2.3 MB |
  | NanoDet-Plus-m-1.5x | 416 | 34.1 | 11.50 ms | 25.49 ms | 2.97G | 2.44M | 4.7 MB / 2.3 MB |

  - Comparison rows from the same README (ARM latency): YOLOX-Nano 416, 25.8 mAP, 0.91M, 1.08G, 23.08 ms; YOLOv5-n 640, 28.4, 1.9M, 4.5G, 44.39 ms; YOLOv4-Tiny 416, 21.7, 6.06M.
  - The README says batch size 80 fits on a GTX1060 6G, and custom data can be VOC XML, YOLO TXT or COCO format.
- **PP-PicoDet** (COCO val mAP 0.5:0.95 / mAP50; CPU = Paddle Inference on an i7-10750H, MKLDNN, **12 threads**; ARM = Snapdragon 865, 4 threads). — [PicoDet README](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.8/configs/picodet/README_en.md)

  | Model | Input | mAP | mAP50 | Params | FLOPs | CPU | ARM |
  |---|---|---|---|---|---|---|---|
  | XS | 320 | 23.5 | 36.1 | 0.70M | 0.67G | 3.9 ms | 7.81 ms |
  | XS | 416 | 26.2 | 39.3 | 0.70M | 1.13G | 6.1 ms | 12.38 ms |
  | S | 320 | 29.1 | 43.4 | 1.18M | 0.97G | 4.8 ms | 9.56 ms |
  | S | 416 | 32.5 | 47.6 | 1.18M | 1.65G | 6.6 ms | 15.20 ms |
  | M | 416 | 37.5 | 53.4 | 3.46M | 4.34G | 12.7 ms | 28.39 ms |

  - The page itself states no licence. The earlier note records PaddleDetection as Apache-2.0 ([crowded_small_person_detection.md](/root/swarm_dev/research_notes/Night%20group%20tracking%20datasets%20and%20papers/crowded_small_person_detection.md)).
  - The README names a "PicoDet-S-Pedestrian" model (linked from PP-TinyPose) but gives no metrics for it.
  - Single-GPU training: divide `base_lr` by 4.
- **DAMO-YOLO light models** (416 px, Xeon 8163, OpenVINO): Ns 32.3 mAP, 4.08 ms, 1.56 GFLOPs, 1.41M; Nm 38.2, 5.05 ms, 2.71M; Nl 40.5, 6.69 ms, 5.69M.
  - Earlier note: [cpu_speed_small_models.md](/root/swarm_dev/research_notes/Moonlit%20night%20crew%20mistake%20fixes/cpu_speed_small_models.md), citing [arXiv 2211.15444](https://arxiv.org/abs/2211.15444).
  - The licence was not confirmed in this round or the earlier one. A search found no licence statement [snippet]. — [DAMO-YOLO repo](https://github.com/tinyvision/damo-yolo)
- **FastestDet:** 0.24M parameters, 352 px, COCO mAP 13.0 / AP50 25.3, 4.33 ms on an i7-8700 with ncnn, BSD-3-Clause (earlier note). — [FastestDet](https://github.com/dog-qiuqiu/FastestDet)
- **RTMDet-tiny:** 41.1 AP, 4.8M parameters, 8.1 GFLOPs at 640, Apache-2.0 via MMDetection (earlier note). MMYOLO's re-implementation is GPL-3.0. — [RTMDet README](https://github.com/open-mmlab/mmdetection/blob/main/configs/rtmdet/README.md)
- **Ultralytics licensing.**
  - "All Ultralytics YOLO trained models fall under the AGPL-3.0 License by default."
  - Closed commercial use, including SaaS/API and embedded deployment, needs an Enterprise License. "Using a custom dataset does not change the license of the resulting model."
  - Roboflow, an authorised reseller, says custom-trained versions of AGPL-3.0 models "are still AGPL-3.0". — [Ultralytics licensing](https://www.ultralytics.com/license); [Ultralytics blog](https://www.ultralytics.com/blog/is-yolo-free-for-commercial-use); [Roboflow](https://roboflow.com/ultralytics)

### Inferences
- **Budget fit (derived).** At FP32 (4 bytes per parameter), a 1.4 MB slot holds about 0.35M parameters; FP16 storage holds about 0.7M. So "~1.4 MB" corresponds to PicoDet-XS (0.70M) or NanoDet-m (0.95M, 1.8 MB FP16) only if the weights are stored in FP16 or INT8 (see Section 4).
- **CPU budget.** Within the 50 MB total there is room for NanoDet-Plus-m (2.3 MB FP16, 4.7 MB FP32 derived) or PicoDet-S (1.18M, about 4.7 MB FP32 derived) in place of the 1.4 MB nets. Their latencies at 320-416 (5-8 ms on a 6-core desktop CPU) suggest well under 50 ms on 2 cores, but this must be measured on the target (inference).
- **Use them as training recipes as much as architectures (inference).** The transferable parts are the training-only components: GFL/VFL heads, dynamic soft label assignment (DSLA/SimOTA/TAL) and the assign-guidance module. These can be added to the existing CenterNet nets, or the nets can be swapped for NanoDet-Plus or PicoDet trained on renders.
- **Licences.** Ultralytics code must not be used to train anything that ships, because trained weights inherit AGPL. YOLOX, NanoDet, PaddleDetection (PicoDet), MMDetection (RTMDet) and FastestDet are permissive.

### Gaps
- No vendor publishes 2-thread x86 ONNX Runtime latencies for these models. All published CPU numbers use OpenVINO or Paddle Inference with 6-12 threads.
- DAMO-YOLO's licence remains unverified.
- No small-person (aerial) AP for NanoDet or PicoDet at these sizes was found.

---

## 4. Knowledge distillation from a large render-trained teacher, and INT8 quantization on x86

### Takeaway
- **Localization distillation (LD) is the measured best KD for dense detectors.** It moved a ResNet-18 GFL student by +1.7 AP, +2.2 AP75 and +1.3 APs, with no inference cost. Distilling the box (edge distributions) matters much more than distilling class scores: +1.0 AP for LD vs +0.1 for classification KD.
- **With unlimited renders, a large teacher is cheap to train and distil (inference).**
- **INT8 is not a free win on x86 without VNNI.** In the earlier note's sources, static INT8 ResNet-50 in ONNX Runtime ran 1.76x slower than FP32 on a non-VNNI Core i9. AP on objects under 12 px fell 35% after ORT INT8 post-training quantization.
- **Use INT8 or FP16 for file size, not speed, unless the CPU has VNNI.**

### Cited Findings
- **LD (localization distillation; ResNet-101 GFL teacher at 44.7 AP; COCO val):**

  | Student | AP | AP75 | APs |
  |---|---|---|---|
  | ResNet-18, no LD | 35.8 | 38.2 | 18.9 |
  | ResNet-18, LD | 37.5 | 40.4 | 20.2 |
  | ResNet-34, no LD | 38.9 | 42.2 | 21.5 |
  | ResNet-34, LD | 41.0 | 44.6 | 23.2 |
  | ResNet-50, no LD | 40.1 | 43.1 | 23.3 |
  | ResNet-50, LD | 42.1 | 45.6 | 24.5 |

  - The same LD on other ResNet-50 detectors: RetinaNet 36.9 → 39.0; FCOS 38.6 → 40.6; ATSS 39.2 → 41.6 AP (AP75 42.4 → 45.3).
  - Component ablation (ResNet-50): classification KD only 40.2 AP; LD only 41.1; LD + "valuable localization region" LD 41.8; all combined 42.1. "Localization knowledge distillation is more important and efficient than semantic knowledge distillation."
  - Against feature imitation: FitNets 40.7, Fine-Grained 41.1, DeFeat 40.8, GI imitation 41.5, LD 42.1, LD + GI 42.4 AP.
  - Best temperature τ = 10. GFocal inference cost is unchanged. — [arXiv 2102.12252](https://ar5iv.labs.arxiv.org/html/2102.12252)
- **Earlier note (not re-read this round):** PKD, CrossKD, FGD and ScaleKD are catalogued with numbers. Structured pruning plus channel-wise distillation took a VisDrone YOLOv8m from 49.6 to 13.3 GFLOPs for a reported AP50 drop "by only 2.7%". — [cpu_speed_small_models.md](/root/swarm_dev/research_notes/Moonlit%20night%20crew%20mistake%20fixes/cpu_speed_small_models.md); [arXiv 2509.12918](https://arxiv.org/abs/2509.12918)
- **INT8 speed on x86 (from the earlier note's source).** The identical static INT8 QDQ ResNet-50 in ONNX Runtime:
  - Core i9-10900K without VNNI: 9.28 → 16.34 ms, **1.76x slower**;
  - Cortex-A76 with dot-product: 1.83x faster.
  - INT8 outputs matched on only 958-965 of 1,000 inputs across CPUs with different integer kernels. — [arXiv 2609.16085](https://arxiv.org/abs/2609.16085)
- **INT8 accuracy on tiny objects (from the earlier note's source; bachelor thesis, not peer reviewed).** YOLO11n on XS-VID (mean object 10.6 px), ORT INT8 post-training quantization:
  - AP 0.181 → 0.162; AP75 0.185 → 0.154;
  - **AP on 0-12 px objects 0.034 → 0.022 (-35%)**; 12-20 px 0.073 → 0.057;
  - identity switches +30%;
  - quantization-aware training made it worse (AP 0.106). — [LIACS thesis](https://theses.liacs.nl/pdf/2025-2026-JohannsenL.pdf)
- **OpenVINO INT8 on recent Intel CPUs (YOLO26n):** 1.18-1.95x faster with mAP 0.4734 → 0.4720 (earlier note). — [Ultralytics OpenVINO page](https://docs.ultralytics.com/integrations/openvino/)
- **Storage size:** NanoDet-Plus-m is 2.3 MB in FP16 and 1.2 MB in INT8. — [NanoDet README](https://github.com/RangiLyu/nanodet)

### Inferences
- **Recipe (inference).**
  1. Train a 5-20M-parameter teacher with a GFL head on the same render distribution, at higher input resolution. Use many more renders than the student needs.
  2. Distil into the 1.4 MB student with LD on the box distributions (τ ≈ 10), plus QFL soft targets from the teacher's IoU-aware scores.
  3. Pseudo-labels are not needed, because renders carry exact labels. KD supplies "dark knowledge" about ambiguous edges (legs hidden), which is exactly where AP75 is lost.
  - Expected size: +1.5-2 AP and +2 AP75 (from LD on ResNet-18). The APs gains were the smallest (+1.3).
- **INT8 (inference).** Keep detector compute in FP32 unless the validator CPU has AVX-512 VNNI or AVX-VNNI. If file size matters, store weights as FP16 or INT8 and dequantize at load time, so compute stays FP32 (this weight-only storage trick is untested; see the earlier note's Gaps). Any INT8 candidate must be re-checked for tiny-person recall and box IoU by height bin.

### Gaps
- No distillation result for students under 2M parameters, or for a render-only teacher/student pair, was found.
- No measured INT8 result for NanoDet or PicoDet under ONNX Runtime on AVX2 was found.

---

## 5. Tiling and higher input resolution vs model width for small objects on CPU (SAHI, P2)

### Takeaway
- **For small objects, resolution and slicing beat width.**
  - SAHI slicing at inference raised VisDrone AP50 by +5.1-5.3. Slicing-aided fine-tuning plus SAHI gave +12.7-14.1.
  - The cost is linear in the number of slices.
- **On COCO, the AP trade between resolution and width is about even:**
  - NanoDet-Plus-m: 416 px 1.0x gives 30.4 AP at 8.32 ms; 320 px 1.5x gives 29.9 AP at 7.21 ms.
  - PicoDet: S at 320 (29.1 AP, 4.8 ms) beats XS at 416 (26.2 AP, 6.1 ms).
- **For people 10-20 px tall, the earlier note's evidence favours resolution:** +25% from 640 → 1280 vs +6% from a P2 head.

### Cited Findings
- **SAHI, VisDrone test-dev, AP50 / AP50-small.**

  | Model | Full-image inference | + SAHI slicing | + slice fine-tuning + SAHI |
  |---|---|---|---|
  | FCOS | 25.8 / 14.2 | 31.0 / 19.8 | 38.5 / 25.9 |
  | VFNet | 28.8 / 16.8 | 33.9 / 22.4 | 42.2 / 29.6 |
  | TOOD | 29.4 / 18.1 | 34.7 / 23.8 | 43.5 / 31.7 |

  - Slices: 640 × 640 with 25% overlap. Training patches 480-640 px.
  - "Increases the computational time linearly, while keeping memory requirements fixed". No timings are given.
  - Several headline percentages in the paper do not match its tables (for example, the FCOS SAHI gain of 6.8 vs 31.0 − 25.8 = 5.2 derived). — [arXiv 2202.06934](https://ar5iv.labs.arxiv.org/html/2202.06934)
- **Resolution vs width on COCO:** see the NanoDet and PicoDet tables in Section 3. — [NanoDet README](https://github.com/RangiLyu/nanodet); [PicoDet README](https://github.com/PaddlePaddle/PaddleDetection/blob/release/2.8/configs/picodet/README_en.md)
- **Earlier note: P2 and resolution.**
  - VisDrone: 640 → 1280 input gave about 25% better small-object detection, vs +6% for a P2 layer.
  - A P2 branch on YOLOX-Nano raised small-object AP by 31.1% (relative).
  - On 10.6 px objects, all nano YOLOs score about the same (AP 0.179-0.186), so extra width buys little. — [cpu_speed_small_models.md](/root/swarm_dev/research_notes/Moonlit%20night%20crew%20mistake%20fixes/cpu_speed_small_models.md); [MDPI 16(7):3559](https://www.mdpi.com/2076-3417/16/7/3559); [arXiv 2606.09081](https://arxiv.org/abs/2606.09081)
- **Ultralytics guidance:** small objects benefit from training at "native or higher resolution", and the test size should equal the training size. — [Ultralytics tips](https://docs.ultralytics.com/yolov5/tutorials/tips_for_best_training_results/)
- **SAHI's code is MIT-licensed** (earlier note). — [SAHI](https://github.com/obss/sahi)

### Inferences
- **Tiling on 2 cores (inference).** Full SAHI tiling of every frame multiplies detector time by the slice count (4-9x), so it is affordable on 2 cores only for the 1.4 MB nets and only when the detector is a small share of the 500 ms. The cheaper option is SAHI-style *training* (slice crops at native resolution, the "slice fine-tuning" column, the larger share of the gain) together with single-pass inference at the highest native resolution that fits.
- **Where to slice (inference).** Restrict inference slicing to the far band where people are under about 15 px (the far-strip idea from the earlier round).
- **Width vs resolution (inference).** Spend extra FLOPs on stride-4/8 feature resolution, not on wider deep layers.

### Gaps
- No measured 2-core ONNX Runtime timing of SAHI on a tiny detector was found.
- No study compares width and resolution for persons under 20 px at fixed FLOPs.

---

## 6. Public synthetic person datasets and generators (aerial or oblique) and their licences

### Takeaway
Ready-made aerial synthetic person data with a clearly commercial-friendly licence is scarce:
- **SynDrone:** CC-BY per its arXiv listing [snippet], 72K samples, urban UAV scenes.
- **Archangel-Synthetic:** 4.4M images, poses stand / squat / prone; licence not found.
- **PeopleSansPeople:** Apache-2.0 generator code per the earlier note, but its RenderPeople human assets are not distributed.
- **Unity Perception:** Apache-2.0, but discontinued.
- **BlenderProc:** GPL-3.0. This covers the tool code; whether rendered outputs are covered was not checked.

Because this project's simulator renders unlimited labelled frames, its own renders remain the safest commercial training source.

### Cited Findings
- **PeopleSansPeople.**
  - 490K-image benchmark; 28 human models, 39 Mixamo animations, 1,600 background textures, 21,952 clothing textures.
  - "Due to RenderPeople redistribution and licensing policies, we do not provide direct access to the 3D human assets." Animations come from Mixamo under its own terms. — [arXiv 2112.09290](https://ar5iv.labs.arxiv.org/html/2112.09290)
  - The generator itself is Apache-2.0 (earlier note). — [repository](https://github.com/Unity-Technologies/PeopleSansPeople)
- **Unity Perception package:** Apache License 2.0. The repository notes the project "has been discontinued and is no longer supported by Unity" [snippet]. — [com.unity.perception](https://github.com/Unity-Technologies/com.unity.perception); [Unity Perception paper, arXiv 2107.04259](https://ar5iv.labs.arxiv.org/html/2107.04259)
- **BlenderProc (DLR):** GPL-3.0; a Python API over Blender for photoreal synthetic datasets [snippet]. — [BlenderProc README](https://github.com/DLR-RM/BlenderProc/blob/main/README.md); [DLR page](https://www.dlr.de/en/rm/research/publications-and-downloads/software/blenderproc)
- **SynDrone (University of Padova):** multi-modal UAV dataset for urban scenarios, 72K labelled samples; the downloadable dataset is CC-BY per the arXiv listing [snippet]. — [arXiv 2308.10491](https://arxiv.org/abs/2308.10491v1)
- **Archangel.**
  - Three sub-sets: Real, Mannequin and Synthetic (Unity).
  - Synthetic part: desert terrain, 8 characters × 3 poses (stand, squat, prone), camera altitude and radius metadata, 4.4M images [snippet].
  - Licence and download terms were not found. — [arXiv 2209.00128](https://arxiv.org/abs/2209.00128v2)
- **"Exploring the Impact of Synthetic Data for Aerial-view Human Detection" (arXiv 2405.15203).**
  - Studies which real reference data, synthetic selection and synthetic pool drive sim-to-real transfer, and introduces a Mahalanobis-distance domain-gap measure. The abstract gives no numbers.
  - The arXiv paper is CC BY 4.0; that is the paper's licence, not a data licence. — [arXiv 2405.15203](https://arxiv.org/abs/2405.15203)
- **MakeHuman:** CC0 assets with no claim over renders. This was in the earlier note and is the cleanest body-model source for extra renders. — [daytime_datasets_and_licences.md](/root/swarm_dev/research_notes/Daytime%20patrol%20mistake%20reduction/daytime_datasets_and_licences.md)

### Inferences
- **External synthetic sets are not worth using here (inference).** The project's evidence that mixing real crops hurt, plus PTL's finding that naive merging of external virtual data hurt, suggest that external synthetic sets would act like a domain shift rather than extra data. At most, use them as pre-training before render fine-tuning, the only mixing pattern that helped in-project (+1-2 points), and only if the licence is clear: SynDrone CC-BY, or PeopleSansPeople-style generation with self-owned assets.
- **GPL tools (inference).** GPL-3.0 tools such as BlenderProc normally bind the tool's code, not images it renders. This was not verified for BlenderProc. Neither GPL nor AGPL code should be bundled into what ships.

### Gaps
- Licence terms for Archangel were not found. SynDrone's CC-BY variant (BY vs BY-NC) was not read from the download page itself.
- No public synthetic set with stooping or under-table, frozen, or panel-occluded person poses was found beyond Archangel's squat and prone poses.

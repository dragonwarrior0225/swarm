# Moonlit nights: RGB-thermal fusion, multi-frame evidence, prone people and colour identity

Scope note (sources accessed 2026-12-08). Items already in the two earlier catalogues (`/root/swarm_dev/reports/Drone patrol datasets and papers.md` and `/root/swarm_dev/reports/Night group tracking datasets and papers.md`) appear only where they remain the best answer. They are marked "(earlier catalogue)". "Not opened" means only an abstract page or a search snippet was seen. All millisecond costs for 2 CPU cores are my estimates from operation counts, not measurements.

Geometry used throughout (my derivation from the brief, not a source): a 1.75 m person about 100 m away is about 9 px tall. The thermal camera therefore resolves about 0.19 m per pixel at 100 m, which means a focal length of about 515 px. From 19 m altitude the line of sight at 100 m is about 10.8° below horizontal.

## 1. Illumination-aware RGB-thermal fusion: which methods give the biggest night gain, and how cheap can they be?

### Takeaway
At night almost all the signal comes from thermal. On KAIST at night the log-average miss rate is 27.42% for colour alone and 7.76% for thermal alone. Even so, adding a separately trained colour detector through Bayesian late fusion (ProbEn, which multiplies the two posterior odds) cut night misses to 5.41%, or 4.89% with three detectors. The fusion step itself is a few arithmetic operations per box. Plain score averaging is the trap: it gave 19.53% over the full day, worse than either detector alone.

Learned illumination gates (IAF R-CNN, IACMDF) contribute little, about 0.7 points at night in the only ablation found. For this patrol the "gate" is best implemented as a weight on the colour log-odds that depends on lux, fitted on simulator renders.

### Cited Findings
**Late fusion of two separately trained detectors**
- ProbEn ("Multimodal Object Detection via Probabilistic Ensembling", Chen, Shi, Ye, Mertz, Ramanan, Kong; ECCV 2022, oral) is a non-learned rule derived from Bayes' rule, assuming the modalities are independent given the label.
  - The rule is p(y|x1,x2) ∝ p(y|x1)·p(y|x2)/p(y); for M modalities the product is divided by p(y)^(M−1).
  - Uniform priors are the default and reportedly work even on imbalanced data.
  - When one modality does not fire, it is handled by marginalisation.
  - Boxes are fused as a precision-weighted average. The "v-avg" variant, which uses variances predicted by the detector, is best.
  - Sources: [arXiv abstract](https://arxiv.org/abs/2104.02904); [full text](https://ar5iv.labs.arxiv.org/html/2104.02904).
- KAIST log-average miss rate (%) in ProbEn's experiments, Day / Night / All ([ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904)):
  - colour only: 14.56 / **27.42** / 18.67
  - thermal only: 24.59 / **7.76** / 18.99
  - early fusion: 26.30 / 6.61 / 19.36
  - mid fusion: 17.55 / 9.30 / 14.48
  - max-score fusion (NMS over both detectors' boxes): 13.25 / 6.42 / 10.78
  - ProbEn (v-avg): 9.93 / **5.41** / 8.50
  - ProbEn3 (three detectors): 9.07 / **4.89** / 7.66
- Averaging scores fails ([ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904)):
  - Average-score fusion gives 19.53 over the full day, against 10.78 for max/NMS and 8.62 for ProbEn with the argmax box.
  - Averaging logits gives 16.28.
  - Summing logits is what ProbEn does, and it does best.
- FLIR (an unaligned colour-thermal set; AP50, Day / Night / All) ([ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904)):
  - thermal only: 75.35 / 82.90 / 79.24
  - average-score fusion: 81.34 / 84.69 / 82.65
  - max-score fusion: 81.91 / 84.42 / 83.14
  - ProbEn3 (v-avg): 82.21 / **85.56** / 83.76
- Fusing off-the-shelf fused detectors (All / Night) ([ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904)):
  - ProbEn3 with MLPD: 6.76 / 5.02.
  - ProbEn3 with GAFF: 5.14 / 3.59, while GAFF alone is 6.48 / **3.46**. Ensembling a strong fused detector gave no night gain.
- ProbEn states no runtime; it only mentions training on one GTX 2080 — [ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904).

**Mid-level fusion with illumination awareness (KAIST, reasonable setting)**
- Comparison table from the IACMDF paper ([Wang, Qian, Wang, Chen, "Illumination-Aware Cross-Modality Differential Fusion Multispectral Pedestrian Detection", Electronics 2023, 12(17), 3576](https://www.mdpi.com/2079-9292/12/17/3576)):

| Method | Backbone | LAMR All / Day / Night (%) | Speed (GPU) |
|---|---|---|---|
| IAF R-CNN | VGG16 | 15.73 / 14.55 / 18.26 | 0.25 s (TITAN X) |
| CIAN | VGG16 | 14.12 / 14.77 / 11.13 | 0.07 s (1080 Ti) |
| MSDS-RCNN | VGG16 | 11.34 / 10.53 / 12.94 | 0.22 s |
| AR-CNN | VGG16 | 9.34 / 9.94 / 8.38 | 0.12 s (1080 Ti) |
| MBNet | ResNet-50 | 8.13 / 8.28 / 7.86 | 0.07 s (1080 Ti) |
| MLPD | VGG16 | 7.58 / 7.95 / 6.95 | 0.012 s (2080 Ti) |
| IACMDF | VGG16 | 6.17 / 7.06 / **4.33** | 0.034 s (P100) |

- ProbEn's table lists the same MBNet and MLPD figures but puts IAF R-CNN at 20.95 and IATDNN at 26.37 over the full day. The two sources therefore disagree on IAF R-CNN, probably because they use different KAIST annotation protocols — [ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904); contradicted by [Wang et al.](https://www.mdpi.com/2079-9292/12/17/3576)
- IACMDF's illumination sub-network ([Wang et al.](https://www.mdpi.com/2079-9292/12/17/3576)):
  - Structure: four 3×3 convolutions (16, 32, 64 and 128 channels, stride 2), global average pooling and two fully connected layers, ending in a softmax over strong and weak illumination.
  - Weighting: colour features are weighted by W_R = 1 + 0.15·I_C·I_V and thermal features by W_T = 2 − W_R, so both weights stay between 0.85 and 1.15.
  - Night ablation: 7.01 (baseline) → 6.49 (+SE) → 5.07 (+differential fusion) → 4.33 (+illumination module and SE). The illumination part is therefore worth about 0.7 points.
- The methods are named in the tables above. Their full titles and venues are from general knowledge and were not opened or re-checked ([ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904); [Wang et al.](https://www.mdpi.com/2079-9292/12/17/3576)):
  - IAF R-CNN: "Illumination-aware Faster R-CNN for robust multispectral pedestrian detection" (Pattern Recognition 2019)
  - IATDNN+IAMSS: "Fusion of multispectral data through illumination-aware deep neural networks for pedestrian detection" (Information Fusion 2019)
  - CIAN: "Cross-modality interactive attention network for multispectral pedestrian detection" (Information Fusion 2019)
  - MBNet: "Improving Multispectral Pedestrian Detection by Addressing Modality Imbalance Problems" (ECCV 2020)
  - MLPD: "MLPD: Multi-Label Pedestrian Detector in Multispectral Domain" (RA-L 2021)
  - GAFF: "Guided Attentive Feature Fusion for Multispectral Pedestrian Detection" (WACV 2021)

**How much colour adds at night on other benchmarks**
- LLVIP ("LLVIP: A Visible-infrared Paired Dataset for Low-light Vision", Jia et al., arXiv 2108.10831) ([LLVIP](https://ar5iv.labs.arxiv.org/html/2108.10831)):
  - Recorded on streets between 18:00 and 22:00, "most images in very dark scenes"; no lux values are given.
  - YOLOv5 AP50: visible 0.908, infrared 0.965 (log-average miss rate 22.59% vs 10.66%).
  - YOLOv3 AP50: visible 0.871, infrared 0.940 (37.70% vs 19.73%).
  - No fused-detection results; the paper states no licence (the earlier catalogue records it as non-commercial).
- WiSARD (IROS 2022) ([WiSARD](https://ar5iv.labs.arxiv.org/html/2309.04453)):
  - Drone images from 20-120 m; 7,141 of 55,942 images were taken at night.
  - YOLOv5 mAP50: visual only 0.892, thermal only 0.977; no fused results.
- (Earlier catalogue) On registered drone pairs, four-channel early fusion beat a late-fusion ensemble by 40.6% in AP75 and thermal alone by 5.8% — [Speth et al. 2022](https://doi.org/10.1002/rob.22082).

**Quality-aware and training-side fusion for drone RGB-T tiny persons (new)**
- AMDR ("Asymmetric Modality Domain Randomization for Drone-Based RGB–Thermal Tiny Person Detection Under Controlled Synthetic Sensor Shifts", Zuo, He, Yang, Lin; Remote Sensing 2026, 18(19), 3384) — [MDPI](https://www.mdpi.com/2072-4292/18/19/3384); [code](https://github.com/Alexanderchaonai/AMDR-Source-Code):
  - Method: training only. Each modality gets its own photometric perturbations: RGB gamma 1.15-1.60 and blur 3-7 px; thermal contrast 0.55-0.85 and Gaussian noise σ 3-9.
  - Results on RGBTDronePerson: clean mAP50 46.89 ± 0.53, which is +2.40 over the baseline (p = 0.0078). Under corruption: +4.19 with RGB blur, +0.83 with RGB gamma, +2.01 with thermal noise.
  - Control: applying the same perturbations to randomly chosen modalities averages the same over 12 corruptions (44.32 vs 44.33; p = 0.084).
  - Cost: nothing at inference. The base detector (QFDet*) costs 485.6 GFLOPs per image pair, 87.6 ms on a laptop RTX 4070.
  - Misalignment and low light were not tested.
- MQCODet ("Modality Quality-Guided Collaborative Optimization for UAV-Based RGB-T Tiny Pedestrian Detection", Li et al., arXiv, Nov 2026) — [arXiv](https://arxiv.org/abs/2611.28850):
  - Uses a scene-level "modality quality" prior both to weight the fusion and to weight the localisation loss; it also refines alignment progressively.
  - Claims state of the art on two drone RGB-T tiny-pedestrian benchmarks and real-time speed on an edge device.
  - The numbers are not on the abstract page (unverified).
- Uncertainty-aware fusion: "Robust Multispectral Pedestrian Detection via Uncertainty-Aware Cross-Modal Learning" (Kim, Park, Ro; MMM 2021) weights each modality's region features by an estimated region uncertainty. A reference list gives a journal version, "Uncertainty-guided cross-modal learning for robust multispectral pedestrian detection", IEEE TCSVT 32(3):1510-1523. Numbers not retrieved — [MMM DOI](https://doi.org/10.1007/978-3-030-67832-6_32).
- AUNet ("Robust Pedestrian Detection with Uncertain Modality", AAAI 2026) accepts any combination of RGB, near-infrared and thermal inputs (not opened) — [arXiv](https://arxiv.org/abs/2602.06363).

### Inferences
- **What fusion can do for the 0.6-0.8 near-misses.** Under ProbEn with a uniform prior, the fused odds are the thermal odds times the colour odds.
  - To reach 0.80, a thermal score of 0.60 needs a colour score of at least 0.73; 0.70 needs at least 0.63; 0.75 needs at least 0.57.
  - In the other direction, a colour score of 0.40 drags a thermal 0.80 down to 0.73.
  - So a weak colour model creates new misses unless its log-odds are down-weighted.
- **Recommended form: "verify-band" late fusion.**
  - Run a small colour crop verifier only on thermal candidates in the ambiguous band (for example 0.5 ≤ s_T < bar), at the location projected from the known poses (§2).
  - Fuse as z = logit(s_T) + w(lux, range, size)·[logit(s_C) − logit(π_C)]. Fit w by logistic regression on held-out simulator flights.
  - Set w = 0 when lux is below a cut-off, when the crop falls outside the colour camera's view, or when crew mates overlap. This is ProbEn's marginalisation: fall back to thermal.
  - Retune the reporting bar on the fused score using hold-out seeds.
- **Cost on 2 CPUs (estimate).**
  - Colour verifier: 0.1-0.3 M parameters on a 32×64 crop is about 5-20 MFLOPs, roughly 0.2-1 ms per crop. Ten candidates per frame take at most 10 ms, and the model is under 1.5 MB.
  - The fusion arithmetic takes microseconds.
  - A full-frame colour detector would roughly double detector time and does not fit the budget.
  - An IACMDF-shaped illumination gate on a 64×64 thumbnail is about 4 M multiply-adds (under 1 ms). A lookup by measured moon lux (the project already has a lux tool) does the same job at no cost.
- **Expected size of the gain.**
  - KAIST at night: thermal 7.76 → 6.42 with max fusion, → 5.41 with ProbEn, which is 17-30% fewer misses (averaged over 0.01-1 false positives per image). FLIR at night: +1.5 to +2.7 AP.
  - The night images in KAIST, LLVIP and FLIR are city scenes with artificial light, far brighter than 0.01-0.2 lux moonlight, so the moonlit gain should be smaller.
  - Measure the colour verifier's AUC on far figures (90-115 m) in each lux bin in the simulator before building anything else.
- **Prefer ProbEn over max fusion.** In verify-band fusion, max can only raise a thermal candidate's score; it can never remove a false alarm. ProbEn can also suppress, which matters under the x5 rule where a false alarm costs as much as a miss.
- **Train with independent degradations per modality (the AMDR idea, cheap in a simulator).** Render the colour stream with randomised lux, gain noise, blur and occasional blackout, independently of thermal, so the verifier learns when colour carries no information.
- **Architecture-level illumination awareness is not where the cheap gain is.** The best night results (GAFF 3.46, IACMDF 4.33) come from mid-fusion networks sized for a GPU. Meanwhile a well-trained thermal-only detector (7.76) already matches 2019-2020 fusion networks such as MBNet (7.86).

### Gaps
- No published RGB-T night result under moonlight alone (0.01-0.2 lux, no street lights), and none broken down for 7-11 px persons.
- No CPU timing for any fusion method was found; every published speed is on a GPU.
- MQCODet and TCSVT uncertainty-guided numbers were not retrieved, and the IAF R-CNN figures conflict between sources (15.73 vs 20.95 over the full day).

## 2. Unaligned or weakly aligned RGB-T fusion when the poses are known but the images are not pixel-registered

### Takeaway
The cameras sit together on one gimbal and the people are 45-110 m away. A homography built from the cameras' relative rotation and intrinsics (the "infinite" homography) therefore maps thermal pixels into the colour image with sub-pixel to roughly 2 px parallax error.

The larger residual errors are timing and calibration: a 20 ms offset during a 30°/s yaw is about 5 px. These are absorbed cheaply. Project each thermal candidate into the colour image with a margin and let the colour verifier search that margin, which is the cheapest form of AR-CNN's "predict the offset" idea.

The learned alignment networks (AR-CNN, CoDAF, C2Former, MQCODet) solve the harder case of unknown misalignment, at GPU-scale cost.

### Cited Findings
- AR-CNN ("Weakly Aligned Cross-Modal Learning for Multispectral Pedestrian Detection", Zhang, Zhu, Chen, Yang, Lei, Liu; ICCV 2019) — [ICCV paper](https://openaccess.thecvf.com/content_ICCV_2019/papers/Zhang_Weakly_Aligned_Cross-Modal_Learning_for_Multispectral_Pedestrian_Detection_ICCV_2019_paper.pdf):
  - Starts from the point that standard colour-thermal pairs are not pixel-aligned, so the same pedestrian sits at different coordinates in each image and direct feature fusion degrades detection.
  - A region-feature alignment module predicts the offset and aligns region features. Robustness was tested by shifting the colour image while keeping the thermal image fixed.
- AR-CNN's KAIST results: 9.34 / 9.94 / 8.38 (All / Day / Night), 0.12 s on a 1080 Ti — [Wang et al. 2023](https://www.mdpi.com/2079-9292/12/17/3576).
- An extended version, "Weakly Aligned Feature Fusion for Multimodal Object Detection" (arXiv 2204.09848), covers RGB-thermal and RGB-depth detection in 2-D and 3-D (not opened) — [arXiv PDF](https://arxiv.org/pdf/2204.09848).
- CoDAF ("Cross-modal Offset-guided Dynamic Alignment and Fusion for Weakly Aligned UAV Object Detection", Liu et al., arXiv June 2025) — [arXiv](https://arxiv.org/abs/2506.16737):
  - Names the causes of drone misalignment as platform motion and asynchronous imaging.
  - Predicts attention-based offsets, aligns with deformable convolution, and fuses with gated attention.
  - Reaches 78.6% mAP on DroneVehicle (vehicles, not people); no cost is reported.
- MQCODet treats "modality quality imbalance and spatial misalignment" as the two causes of cross-modal spatial heterogeneity in drone RGB-T tiny-pedestrian images and refines alignment progressively — [arXiv](https://arxiv.org/abs/2611.28850).
- ProbEn's late fusion works on FLIR, whose pairs are unaligned (+1.5 to +2.7 AP at night over thermal alone; §1) — [ProbEn](https://ar5iv.labs.arxiv.org/html/2104.02904).
- AMDR "does not correct geometric registration or annotation offsets"; misalignment was not tested — [AMDR](https://www.mdpi.com/2072-4292/18/19/3384).
- In WiSARD, ORB feature matching between visual and thermal images "produced mostly erroneous matches" — [WiSARD](https://ar5iv.labs.arxiv.org/html/2309.04453).
- Strip-Fusion ("Strip-Fusion: Spatiotemporal Fusion for Multispectral Pedestrian Detection", RA-L 2026) claims robustness to misalignment and heavy occlusion on KAIST and CVC-14; numbers not given on the abstract page — [arXiv](https://arxiv.org/abs/2601.18008); [code](https://github.com/akanuasiegbu/stripfusion).
- Not opened:
  - AVID: a weakly aligned RGB-infrared benchmark for tiny aerial targets (birds and drones) that separates target size, residual RGB-IR displacement and sensor degradation — [arXiv PDF](https://arxiv.org/pdf/2610.40949).
  - C2Former: a "calibrated and complementary" transformer for RGB-infrared detection — [arXiv PDF](https://arxiv.org/pdf/2306.16175).
  - HAFM-Net: drone salient-object detection on misaligned RGB-T without explicit registration — [Remote Sensing 2026](https://www.mdpi.com/2072-4292/18/12/2039).

### Inferences
- **Parallax is negligible.** Disparity d = f·B/Z with f ≈ 515 px (from the brief's pixel sizes):
  - Baseline B = 5 cm: 0.57 px at 45 m, 0.23 px at 110 m.
  - B = 20 cm: 2.3 px at 45 m, 0.9 px at 110 m.
  - So H = K_C·R_CT·K_T⁻¹, computed once per frame from the known poses, is enough. A ground-plane homography is needed only if the baseline is tens of centimetres.
- **Timing dominates.** A 30°/s yaw with a 20 ms capture offset is 0.0105 rad, about 5 px. Interpolate each camera's pose to its own exposure timestamp. For a 7-11 px figure, 2-5 px is 20-50% of its height, so four-channel early fusion (Speth) is safe only if the simulator shows the residual is under about 1 px.
- **Recommended pipeline.**
  1. The thermal detector produces candidates.
  2. Map each box into the colour image with H.
  3. Crop with a margin of max(3 px, 0.3 × box size) in colour pixels.
  4. Run a fully convolutional colour verifier with global max-pooling over the margin. This absorbs residual offsets, AR-CNN's idea without its offset network.
  5. Fuse as in §1.
  6. Train the verifier on simulator crops with random offsets up to ±margin and random scale changes of ±10%.
- **Cost (estimate).** One 3×3 matrix product per frame, projection of at most 10 boxes, and crops and resizes under 0.1 ms each: negligible next to the verifier itself (§1).
- **If the colour camera has finer angular resolution than the thermal camera**, far people cover more colour pixels, which helps both verification and colour identity (§5). Check the simulator's colour field of view and resolution first.

### Gaps
- No paper found evaluates pose-based (non-learned) RGB-T registration for drone person detection. All learned-alignment papers report GPU speed only. Numbers for C2Former, AVID and HAFM-Net were not read.

## 3. Multi-frame evidence for tiny, low-contrast thermal people seen from a moving drone

### Takeaway
Evidence can be accumulated at three levels:
- **Pixel level.** Integrate frames registered by the drone's pose. Airborne optical sectioning raised person AP from 24.8% (single frames) to 92.2% (integral images) in forest search and rescue. It suits frozen and prone people best, because they lie on the plane the frames are registered to (the ground).
- **Input level.** Stack frames as detector input (earlier catalogue: AP50 51.2 → 76.9 at 2 fps).
- **Track level.** Sum calibrated per-look log-likelihood ratios against Wald's sequential-test thresholds. Six independent looks at a calibrated 0.7 confirm a person at a 1% false-confirmation rate. This is the cheapest option and the one aimed most directly at the 0.6-0.8 near-misses.

Deep multi-frame infrared small-target networks and classical track-before-detect target moving point targets; their motion cue disappears for people who freeze.

### Cited Findings
**Track-level confidence: log-likelihood ratio (LLR) scores and the sequential probability ratio test (SPRT)**
- SPRT (Wikipedia):
  - The score S_i = S_(i−1) + log Λ_i accumulates the per-observation log-likelihood ratio.
  - Accept H1 when S ≥ b ≈ log((1−β)/α); accept H0 when S ≤ a ≈ log(β/(1−α)).
  - The bounds are approximate in discrete time; the test was later proven optimal by Wald and Wolfowitz.
  - Source: [Wikipedia: Sequential probability ratio test](https://en.wikipedia.org/wiki/Sequential_probability_ratio_test).
- Score-based track logic in MATLAB ([trackScoreLogic](https://www.mathworks.com/help/fusion/ref/trackscorelogic.html)):
  - The score is the log-likelihood that the track is real; it rises on hits and falls on misses.
  - Confirm when the score reaches the confirmation threshold. Delete when the score minus its maximum falls below the deletion threshold (defaults 20 and −5).
  - Example: with Pd = 0.9, Pfa = 1e-6, β = 0.1 and volume 1, the first hit gives a score of 11.4076.
  - Reference cited: Blackman and Popoli, *Design and Analysis of Modern Tracking Systems* (1999).
- History-based (M-of-N) logic: confirm on 3 hits in the last 5 updates; delete after 6 consecutive misses — [MathWorks, Introduction to Track Logic](https://www.mathworks.com/help/fusion/ug/introduction-to-track-logic.html).
- "Tracking-Aided Classification of Targets Using Multihypothesis Sequential Probability Ratio Test" (Gao, Liu, Li; IEEE Transactions on Aerospace and Electronic Systems 54(1):233-245, 2018; FUSION 2014 conference version) — [XJTU record](https://scholar.xjtu.edu.cn/en/publications/tracking-aided-classification-of-targets-using-multihypothesis-se/); [DOI](https://unpaywall.org/10.1109%2FTAES.2017.2747958):
  - Accumulates feature (classifier) evidence along a track and decides the class with a multi-hypothesis sequential test (Armitage) that has tracking built in.
  - Shows analytically that kinematic measurements improve classification in a special case.
- (Earlier catalogue) Wald 1948 on SPRT optimality and van Keuk 1998 on SPRT for sequential track extraction — [Wald](https://www.projecteuclid.org/euclid.aoms/1177730197); [van Keuk](https://manuscript.isc.ac/Inventory/49/1437491.htm).

**Pixel-level integration of pose-registered thermal frames (airborne optical sectioning, AOS)**
- "Search and Rescue with Airborne Optical Sectioning" (Schedl, Kurmi, Bimber; Nature Machine Intelligence 2020) — [Nature MI](https://www.nature.com/articles/s42256-020-00261-3); [full text](https://ar5iv.labs.arxiv.org/html/2009.08835):
  - Hardware: an octocopter with a FLIR Vue Pro (9 mm lens).
  - Aperture: 30×30 m with 1 m spacing, about 360 images per integral image. Poses came from COLMAP on co-mounted RGB images; the focus plane was set from the known altitude and refined.
  - Results: integral images reached AP 92.2% (precision 96.4%, recall 93%), finding 53 of 57 people with 2 false positives. Single raw images reached at best AP 24.8% (18.0% without histogram equalisation).
  - Speed: integrating 360 images took about 60 ms on a GPU; integration plus classification took about 200 ms on a Raspberry Pi with a Neural Compute Stick.
  - Failure modes: pose errors, non-planar ground (defocus), sun-warmed branches. Moving people were not evaluated.
- A later AOS study (Scientific Reports 2022) used overlapping integral images. Despite imprecise poses, it classified people about as well as precise-pose sampling (search summary; not opened) — [PMC8907346](https://pmc.ncbi.nlm.nih.gov/articles/PMC8907346).

**Multi-frame detectors for small infrared or aerial targets (new items)**
- DTUM ("Direction-Coded Temporal U-Shape Module for Multiframe Infrared Small Target Detection", IEEE TNNLS 2023) is a temporal module that plugs into most single-frame infrared small-target networks. It comes with the NUDT-MIRSDT dataset — [DOI](https://doi.org/10.1109/TNNLS.2023.3331004).
- TGMNet (Remote Sensing 2026, 18(15), 2578): five consecutive frames instead of one improve mAP50 by 5.07 and F1 by 2.76 on moving infrared small targets (abstract-level) — [MDPI](https://www.mdpi.com/2072-4292/18/15/2578).
- MI-DETR (arXiv 2603.05071) builds a separate motion pathway from consecutive frames for moving infrared small targets (not opened) — [arXiv PDF](https://arxiv.org/pdf/2603.05071).
- A 2025 paper argues that sliding-window multi-frame methods miss global temporal context (not opened) — [arXiv 2508.15415](https://arxiv.org/pdf/2508.15415).
- "Dogfight: Detecting Drones from Drones Videos" (CVPR 2021): for very small targets filmed from a moving camera, explicit motion information is more useful than generic feature aggregation (abstract-level) — [arXiv PDF](https://arxiv.org/pdf/2103.17242).
- "Video Tiny-Object Detection Guided by the Spatial-Temporal Motion Information" (IEEE, 2023) builds motion-strength maps from registered frame sequences to guide where the detector searches (not opened) — [IEEE](https://ieeexplore.ieee.org/document/10208526/).
- "Spatio-temporal object detection from UAV on board cameras" (Cores et al., CAIP 2021) adds short-term and long-term aggregation modules (not opened) — [PDF](http://persoal.citius.usc.es/manuel.mucientes/pubs/Cores21_caip.pdf).
- Earlier catalogue, still the best-evidenced input-level and post-detection tricks:
  - Stacking registered previous frames: AP50 51.2 → 76.9 at 2 fps, 76.7 with past frames only; the paper notes that a moving camera needs registration first — [Corsel et al., WACVW 2023](https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Corsel_Exploiting_Temporal_Context_for_Tiny_Object_Detection_WACVW_2023_paper.pdf).
  - Homography warping before using motion — [Wang and Zhang 2026](https://arxiv.org/html/2605.22605).
  - Previous detections fed as an input heatmap — [CenterTrack](https://ar5iv.labs.arxiv.org/html/2004.01177).
  - Track-level score averaging, +6.47 mAP for 2.58 ms — [REPP](https://ar5iv.labs.arxiv.org/html/2009.11050).

### Inferences
- **How many looks a near-miss needs.** Convert each calibrated per-look score s into λ = logit(s) − logit(π). With π = 0.5, α = 1% (false confirmation) and β = 5% (missed confirmation), the confirm threshold is b = ln(95) ≈ 4.55. Independent looks needed by per-look score:

| Per-look score | 0.60 | 0.65 | 0.70 | 0.75 |
|---|---|---|---|---|
| Looks to confirm | 12 | 8 | 6 | 5 |

  This replaces a per-frame bar plus a repeat count with one principled rule. A figure seen six times at 0.7 gets reported; one seen once at 0.81 does not.
- **Looks are not independent.** Consecutive frames from almost the same viewpoint carry correlated scores. Discount them: count one look per few metres of drone travel or a few degrees of bearing change, or divide λ by a variance-inflation factor fitted on the replay logs, which hold true identities on every frame.
- **Persistent clutter defeats a naive SPRT.** A static warm object (inverter, transformer, animal bedding) scores the same way on every look and will be "confirmed". Compute λ against a clutter model for that location: a per-cell prior π(cell) from people-free renders and the surveyed site map.
- **Choose α from the false-alarm budget.** Expected false alarms per flight ≈ (number of non-person tracks per flight) × α. For example, 20 clutter tracks × α = 0.005 gives 0.1 false alarms per flight.
- **Ground-plane evidence grid (cheapest form of track-before-detect for people who freeze).**
  - Project each detection's foot point through the pose into 0.5 m ground cells and add its discounted λ.
  - For a cell in view at a range where the detection probability P_D is high but nothing was detected, add the miss increment log((1−P_D)/(1−P_FA)).
  - Report when a cell cluster crosses b.
  - Frozen and prone people need no association. Cost: under 100 cell updates per frame, microseconds.
- **Multi-frame crop verifier (AOS in miniature).**
  - For each ambiguous candidate, resample a 32×32 thermal patch at its ground location from the last N frames using the pose, refine by 1-2 px with phase correlation, then average the patches or stack them as channels and classify.
  - Registering on the ground plane is exact for prone people (about 0.3 m above ground) but smears standing people. My estimate at 100 m: the head of a standing person shifts about 2 px per 5 m of sideways drone travel. Keep N ≤ 4 frames within about 5 m of travel, or register at mid-body height (about 0.9 m) for upright candidates.
  - Cost: a 4×32×32 input to a 1-5 MFLOP classifier, under 1 ms per candidate.
- **Running people.** A frame difference after pose warping adds strong motion evidence (Wang and Zhang; Dogfight's motion argument).
- **Do not port the deep multi-frame infrared small-target networks.** DTUM, TGMNet and MI-DETR are GPU-sized and tuned to moving point targets. Borrow only the idea of a small temporal module behind the single-frame detector.
- **When the test stays undecided, get a better look.** If a candidate sits between a and b after the available looks, route the drone for a closer look. This is the viewpoint-control family that the earlier catalogue already rated as the one that "manufactures evidence".

### Gaps
- No published study combines SPRT or LLR track confirmation with CNN detector scores for tiny people, and no measurement of how correlated detector scores are across consecutive drone frames was found.
- AOS results come from forest search and rescue with about 360-image apertures, not 2-10-frame windows in open terrain.
- No CPU timing exists for the multi-frame infrared networks.

## 4. Crouched and prone people from the air in thermal: datasets, accuracy at small sizes, training tricks

### Takeaway
At 90-115 m a prone person is only about 1.5-3 px tall and a crouching one about 5-6 px. That sits at or below Johnson's line between detecting something (1 line pair, about 2 px) and recognising it (4 line pairs, about 8 px). No single far look will make them confident.

The gains come from three places:
- Training on all poses at the right pixel scale (earlier catalogue: lying-person AP 42.2 → 61.0 in ForestPersons).
- Upscaling the far band: 2× input rescaling took a thermal drone person detector from 0.021 to 0.214 mAP50 on HIT-UAV.
- Multiple looks (§3) or flying closer.

The new datasets with lying poses are small, taken from the ground, or have unclear licences.

### Cited Findings
- Johnson's criteria for a 50% chance of success: detection 1.0 ± 0.25 line pairs, recognition 4 ± 0.8, identification 6.4 ± 1.5 across the target; valid only in ideal conditions — [Wikipedia: Johnson's criteria](https://en.wikipedia.org/wiki/Johnson%27s_criteria).
- "Automated Victim Detection from UAV Thermal Infrared Imagery for Nighttime Search and Rescue Using Multi-Pose Ground Camera Data" (Kubo, Yamada, Yoshida; Remote Sensing 2026, 18(14), 2279) — [MDPI](https://www.mdpi.com/2072-4292/18/14/2279):
  - Method: Grounding DINO was fine-tuned on fixed thermal ground-camera footage. The cameras were at 9.8 m and 4.4 m; the second site was chosen for crouching, sitting and lying poses. Each frame was resized to the person heights seen from a drone at 20 m and pasted onto a black 480×360 canvas. Placing it at five positions expanded 1,827 training images to 9,135.
  - Results on their own test images:
    - Parking lot: recall 0.761 → 0.848, but mAP50 fell 0.914 → 0.824.
    - Sports ground: recall 0.08 → 0.40, mAP50 0.221 → 0.471.
    - Sports ground with debris: mAP50 0.071 → 0.185.
    - Night: mAP50 0.32 (30 images).
  - No per-pose metrics are reported.
  - On HIT-UAV, a baseline's mAP50 fell from 0.567 at 60 m to 0.024 at 100-130 m. Their model scored 0.021 at default input size; rescaling the input 2× raised it to 0.214 overall and 0.474 on the 60 m night subset.
  - Their data is not public.
- WiSARD labels sitting, lying down, standing, walking, running and waving at 20-120 m, with 640×512 thermal images (7,141 of them at night). No per-pose results — [WiSARD](https://ar5iv.labs.arxiv.org/html/2309.04453).
- AIResQ: about 9,788 high-resolution thermal images of people in atypical poses, from a drone-like viewpoint (cable cars, bridges, towers), built with alpine rescue organisations — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13338175/). The earlier catalogue counted 17,550 person boxes — [Scientific Data](https://www.nature.com/articles/s41597-026-07663-9).
- (Earlier catalogue) ForestPersons: 64,142 thermal images including sitting and lying people; training on all poses lifted lying AP from 42.2 to 61.0 — [arXiv](https://arxiv.org/html/2603.02541v1). Archangel adds prone and squatting people — [ar5iv](https://ar5iv.labs.arxiv.org/html/2209.00128). PDIWS composites creeping and crawling thermal intruders — [GitHub](https://github.com/thuan-researcher/Intruder-Thermal-Dataset).
- SARHuman ("Infrared Image Human Detection for Search and Rescue Processes", Mendeley Data, April 2024, CC BY 4.0) — [Mendeley](https://data.mendeley.com/datasets/28kr9v2tt9/1):
  - 5,189 infrared images from a FLIR camera at 320×320, with 1-3 people "in different poses".
  - Mostly shot at night, among rocky debris and partial burial, at near and far distances.
  - Platform, altitude and file size are not stated.
- "An infrared dataset for partially occluded person detection in complex environment for search and rescue" (Scientific Data 2025, DOI 10.1038/s41597-025-04600-0). The licence and contents were not verified because the publisher page refused automated access — [library record](https://libmast.utm.my/Record/doaj.art-616b02a205ad40bb8320b215c56dbe49); [Nature](https://www.nature.com/articles/s41597-025-04600-0).
- A "Drone Thermal Video" set from a rescue team's exercises, with volunteers switching between lying, sitting and standing, is described in a 2025 paper; access and licence are unknown (snippet only) — [ResearchGate](https://www.researchgate.net/publication/395167609_Enhancing_Search_and_Rescue_Missions_with_UAV_Thermal_Video_Tracking).
- arXiv 2408.04922 labels bent, kneeling, lying, sitting and upright poses and reports 90% accuracy with segmentation and 85% with YOLOv8-X detection. This comes from a search snippet; the modality and licence were not verified — [arXiv PDF](https://www.arxiv.org/pdf/2408.04922v1).
- Integrating pose-registered frames found partly occluded (forest) people at AP 92.2% against 24.8% for single frames (§3) — [AOS](https://ar5iv.labs.arxiv.org/html/2009.08835).

### Inferences
- **Pixel budget at 100 m** (0.19 m/px, 10.8° below horizontal):
  - Standing person (1.75 m): about 9 px tall.
  - Crouching (1.0-1.2 m): about 5-6 px.
  - Prone: about 0.3 m of body thickness plus length × sin 10.8° (0-0.33 m depending on orientation), so about 1.5-3 px tall. If lying across the line of sight, up to about 9 px wide.
  - At one Nyquist pixel pair per line pair, prone people beyond 90 m are in Johnson's detection-only regime (a warm streak), and crouching people are below recognition. This matches the 0.6-0.8 score band. Appearance in one look cannot reach 0.8 reliably; evidence must come from several looks (§3) or a closer view.
- **Training tricks to apply in the simulator** (no inference cost):
  1. Render prone people in both orientations (along and across the line of sight), plus crouched, kneeling and sitting, in proportion to measured misses (earlier catalogue).
  2. Render at the exact target pixel heights (2-12 px) and label the visible box.
  3. Add hard negatives with similar footprints: warm pipes, cable drums, dogs.
  4. Optionally add a pose head, so the confirmation logic can assign pose-specific likelihoods (keep one reporting bar).
- **Far-band upscaling.** Kubo et al.'s 2× rescale result supports re-running the detector on a 2× upscaled band for the far rows only. If the far band is about 20% of the image height, its cost is about 0.8 of a full-frame pass (estimate). The earlier catalogue's SAHI entry (a single slice) is the same idea.
- **Prone people are the best case for multi-frame integration.** They lie on the ground plane, so ground-registered crops of them do not smear (§3). The multi-frame crop verifier is therefore the strongest single trick for prone figures at range.
- **Thermal contrast of a prone body.** Mostly the clothed back faces the camera, so its contrast is lower than that of uncovered skin. Check that the simulator renders this; it was not verified here.

### Gaps
- No published per-pose detection accuracy against pixel size exists for thermal aerial data. Kubo et al. give no per-pose metrics, and WiSARD does not break results down by pose.
- Licences for the 2025 Scientific Data set, the drone thermal video set and arXiv 2408.04922 were not verified.

## 5. Clothing colour at 0.01-0.2 lux as an identity cue between crew members

### Takeaway
Real-camera evidence says night colour is unreliable for re-identification across cameras:
- On Night600, rank-1 is only 7.75-17.2%.
- Enhancing images before re-identification helped one model and hurt another.
- Extremely dark raw images carry colour bias (a "purple" shift), banding and colour noise, not just random noise.

The patrol's need is much easier: telling apart 3-5 crew mates seen in the same frame under one light source, the moon. There the colour of the light cancels out, and each person's colour can be averaged over the body and over several frames.

A photon budget suggests coarse colour (saturated red against blue against dark) survives at about 0.1-0.2 lux for people covering 100-250 colour pixels. It is marginal at 0.01-0.05 lux and lost for dark clothing. In the competition, the simulator's noise model decides what works, so measure separability per lux bin on the replay logs first.

### Cited Findings
- Moonlight is roughly 0.2 lux and starlight about 0.001 lux (search summary of a PMC article; not opened) — [PMC4895134](https://pmc.ncbi.nlm.nih.gov/articles/PMC4895134).
- Moonlight's colour temperature is about 4,000 K against about 5,800 K for sunlight, so it is warmer, not bluer — [Schneider-Kreuznach knowledge hub](https://schneiderkreuznach.com/en/industrial-optics/knowledge-hub/natural-light-sources). A photography experiment measured about 4,100 K ([Substack](https://kartick.substack.com/p/did-you-know-that-moonlight-is-actually-16-12-09)). The bluish look is a property of human dim-light vision (the Purkinje shift) ([PremiumBeat](https://www.premiumbeat.com/blog/why-color-grade-moonlight-blue/)). None of these is peer-reviewed; treat the figure as approximate.
- "A Physics-based Noise Formation Model for Extreme Low-light Raw Denoising" (Wei, Fu, Yang, Huang; CVPR 2020) — [ar5iv](https://ar5iv.labs.arxiv.org/html/2003.12751):
  - Models raw noise as shot + read (long-tailed) + row + quantisation noise. Row noise is "exacerbated in dim environments".
  - With simpler noise models, "the resulting colors are distorted, the banding artifacts become conspicuous", and BM3D fails on "the color bias".
  - Their model suppresses a "purple" colour shift and chroma artifacts.
  - The regime studied is 100-300× amplification of the signal.
- RL-AWB / LEVI (arXiv 2601.05249, 2026): "low illumination, high ISO settings, and severe chromatic noise violate the statistical assumptions underlying conventional AWB algorithms". LEVI holds 700 night images from an iPhone 16 Pro and a Sony ILCE-6400 at ISO about 500-16,000 — [arXiv](https://arxiv.org/html/2601.05249).
- NCC: 513 night images with measured light colours, released with "Nighttime color constancy using robust gray pixels" (JOSA A 2024, 41(3):476) — [Optica](https://opg.optica.org/abstract.cfm?URI=josaa-41-3-476).
- NightCC (CVPR 2024) adapts colour constancy from labelled daytime data to unlabelled night images — [CVF](https://openaccess.thecvf.com/content/CVPR2024/papers/Li_NightCC_Nighttime_Color_Constancy_via_Adaptive_Channel_Masking_CVPR_2024_paper.pdf).
- "Illumination Distillation Framework for Nighttime Person Re-Identification and A New Benchmark" (Lu et al., arXiv 2308.16486, 2023) — [arXiv](https://arxiv.org/html/2308.16486):
  - Night600: 28,813 images of 600 identities from 8 cameras (1920×1080) on campus roads lit by street lamps, headlights, billboards and starlight.
  - Rank-1 / mAP: IDE+ 7.75 / 3.38, AGW 12.50 / 6.10, TransReID 16.00 / 8.40; the IDF method lifts these to 13.63, 16.00 and 17.20 rank-1.
  - Enhancing images before re-identification (DCE) raised IDE+ rank-1 by 1.33 but lowered AGW's by 1.90 ("unstable").
  - Baselines barely degrade on artificially darkened Market1501 but degrade sharply on real night data. The older Knight set's RGB values are "too close" to reflect real night colour.
  - No dataset licence is stated.
- NightReID (AAAI 2025): a large real night RGB re-identification set, summarised as 1,500 identities, 53,239 images and 6 cameras. The publisher page blocked automated access, so this is unverified — [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/33142/35297); [summary](https://hyper.ai/en/papers/aaai__2025__33142).
- Not opened:
  - VAST-ReID (WACV 2026): a low-light re-identification set with attributes — [CVF](https://openaccess.thecvf.com/content/WACV2026/papers/Khan_VAST-ReID_A_Low-Light_Benchmark_Dataset_for_Person_Re-Identification_with_Visual_WACV_2026_paper.pdf).
  - CENet: night re-identification with multi-domain learning — [arXiv](https://arxiv.org/pdf/2312.16246).
  - NightIR-ReID (IET Image Processing 2026): notes that infrared lacks colour, which makes cross-camera identity hard — [Wiley](https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/ipr2.70504).
- (Earlier catalogue) LMOT gives real low-light tracking identities — [GitHub](https://github.com/xinzwang/LMOT).

### Inferences
- **Photon budget for a real camera** (my estimate). Assumptions: 0.1 lux, clothing reflectance 0.3, f/2 lens, 3 µm pixels, 1/30 s exposure, quantum efficiency 0.6-0.8, and about 1.1×10¹⁶ photons per second per m² per lux for broadband light.
  - That is about 1 electron per colour pixel per frame.
  - Over 200 body pixels: red ≈ 60 e⁻ (50 R pixels). With read noise of 1.5 e⁻ per pixel, the colour signal-to-noise per frame is about 5 at 0.1 lux, about 8 at 0.2 lux and about 0.5 at 0.01 lux. Averaging N frames multiplies it by √N.
  - Result: saturated, distinct colours separate in 1-4 frames at 0.1-0.2 lux. Subtle differences (dark green against dark blue) need about 16 frames. At 0.01 lux even averaging barely recovers colour.
  - Dark clothing (reflectance about 0.05) has 6× fewer photons and reads as black.
  - Faster optics, larger pixels or longer exposure can add about 16× more light, which would move these limits down by about one decade of lux.
- **The simulator decides.** Its colour frames "do show people and clothing colour on moonlit nights", so its noise model is the test that counts. Use the replay logs, which carry true identities:
  1. Project each crew member's thermal box into the colour frame and take the central 50%, to avoid background.
  2. Compute the mean colour (for example normalised r, g or opponent colour axes), but only on frames where the person overlaps no crew mate.
  3. Measure, per lux bin, range bin and number of frames averaged, how well this separates "same person" from "different crew mate" (d′ or AUC).
  4. Build the cue only if the AUC is high (for example above 0.9) at moonlit lux.
- **No colour constancy is needed within a crew.** All crew members in one frame share the moon's light, so under the diagonal (von Kries) model the light's colour cancels in ratios between them.
  - Across long gaps, where camera white balance, exposure or moon elevation change: lock white balance and exposure, or normalise by a scene reference in the same frame, such as the ground's mean colour.
  - Auto white balance is unreliable in this noise regime (RL-AWB).
  - Subtract a dark-reference colour bias first; ELD shows the bias is systematic, so averaging alone will not remove it.
- **How to use the cue.** Add a colour log-likelihood-ratio term to the crew-identity decision, alongside the motion term (Gaussian likelihood of the observed colour under each candidate identity's running mean, inflated by the photon-noise variance). Weight it by lux, and set the weight to zero on dark nights.
  - Bunching limits the gain. While crew mates overlap, colour cannot be sampled, so the cue helps mainly to restore identities after they separate.
  - Thermal identity was previously found to give no gain (project memory), which is a warning that identity mistakes may be driven by geometry rather than appearance. Test the colour term offline with the replay tool before building it.
- **Cost (estimate).** Per tracked person per frame: a masked mean over at most a few hundred pixels, microseconds. No model is needed. The optional dark-reference subtraction uses one image-region mean.

### Gaps
- No study was found that measures clothing-colour classification accuracy against illuminance (0.01-0.2 lux) for real cameras.
- NightReID and VAST-ReID details were not accessible.
- No drone night colour re-identification dataset was found.
- The simulator's colour noise model is unknown and must be measured.
- The moonlight colour-temperature figures come from non-peer-reviewed sources.

## 6. Datasets: night RGB-T pairs from drones and prone-person thermal sets

### Takeaway
No new public set beats the earlier catalogue's picks for night drone RGB-T persons: RGBTDronePerson (CC BY 4.0), NII-CU (non-commercial), and WiSARD (7,141 night images with lying poses).

The new finds are weaker for this purpose:
- DroneRGBT has only point annotations (crowd counting).
- VTSaR could not be verified.
- SARHuman (CC BY 4.0) is low-resolution and its platform is not stated.
- AVID contains birds and drones, not people.

For night colour there are only small colour-constancy sets (NCC 513, LEVI 700) and re-identification sets whose licences are unclear or non-commercial. The simulator remains the only source of moonlit RGB-T crews with identities.

### Cited Findings
| Dataset | Content relevant here | Size | Licence (commercial?) | Where | Status |
|---|---|---|---|---|---|
| DroneRGBT (Peng, Li, Zhu; ACCV 2020, "RGB-T Crowd Counting from Drone: A Benchmark and MMCCN Network") | Drone RGB-T pairs varying in height, lighting (night included) and density; people only; **point** annotations for counting | 3,600 pairs | No licence found | [CVF](https://openaccess.thecvf.com/content/ACCV2020/html/Peng_RGB-T_Crowd_Counting_from_Drone_A_Benchmark_and_MMCCN_Network_ACCV_2020_paper.html); [IEEE DataPort, DOI 10.21227/9zcz-1e29](https://ieee-dataport.org/node/14602) | New |
| VTSaR ("Transformer-Based Person Detection in Paired RGB-T Aerial Images With VTSaR Dataset") | Paired visible-thermal aerial search-and-rescue persons; VTSaRNet reports P 98.3, R 96.78, mAP50 98.73, mAP50:95 73.98 | Not verified (one search summary gave 5,880 pairs, possibly confused with NII-CU) | Not verified | [record](https://library.kab.ac.ug/Record/doaj-art-8ca09ab0048c44d48bda9b81d1fae311/Description) | New; unverified |
| RGBTDronePerson | 6,125 aligned pairs from 50-80 m at 45-60° down; 70,880 boxes (person, rider, crowd); about 94% small persons (proportion from a search snippet) | — | CC BY 4.0 (earlier catalogue) | [page](https://nnnnerd.github.io/RGBTDronePerson/); [MDPI 2025 snippet](https://www.mdpi.com/2072-4292/17/19/3361) | Earlier; still first choice |
| WiSARD (IROS 2022) | 20-120 m; 640×512 thermal; poses include lying and sitting; 15,453 synchronised visual-thermal pairs; 7,141 night images | 55,942 images | Paper states none; earlier catalogue: MIT-style | [site](https://sites.google.com/uw.edu/wisard/); [paper](https://ar5iv.labs.arxiv.org/html/2309.04453) | Earlier |
| SARHuman (Mendeley, 2024) | FLIR 320×320, mostly night, 1-3 people in different poses among rubble | 5,189 images | **CC BY 4.0** (yes) | [Mendeley, DOI 10.17632/28kr9v2tt9.1](https://data.mendeley.com/datasets/28kr9v2tt9/1) | New; platform not stated |
| Infrared partially occluded persons (Scientific Data 2025) | Drone infrared search and rescue in complex scenes | Not verified | Not verified | [Nature](https://www.nature.com/articles/s41597-025-04600-0) | New; unverified |
| Drone Thermal Video (2025) | Rescue-team exercises; lying, sitting and standing changes | Not verified | Not verified | [ResearchGate](https://www.researchgate.net/publication/395167609_Enhancing_Search_and_Rescue_Missions_with_UAV_Thermal_Video_Tracking) | New; unverified |
| AIResQ | High-resolution thermal; atypical poses; elevated viewpoints | About 9,788 images; 17,550 boxes | See earlier catalogue | [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13338175/) | Earlier |
| AVID (arXiv 2610.40949) | Weakly aligned RGB-IR tiny aerial targets (birds and drones) with a displacement-perturbation benchmark | Not read | Not read | [arXiv](https://arxiv.org/pdf/2610.40949) | New; non-person |
| NUDT-MIRSDT (with DTUM, TNNLS 2023) | Multi-frame infrared small (point) targets | Not read | Not read | [DOI](https://doi.org/10.1109/TNNLS.2023.3331004) | New; non-person |
| NCC (JOSA A 2024) | Night images with measured light colour | 513 | Not read | [Optica](https://opg.optica.org/abstract.cfm?URI=josaa-41-3-476) | New |
| LEVI (RL-AWB, 2026) | Night images from 2 cameras, ISO about 500-16,000, for white balance | 700 | Release not confirmed | [arXiv](https://arxiv.org/html/2601.05249) | New |
| Night600 | Night RGB re-identification, 8 cameras, street lighting | 28,813 images / 600 identities | None stated | [arXiv](https://arxiv.org/html/2308.16486); [GitHub](https://github.com/Alexadlu/IDF) | New |
| NightReID (AAAI 2025) | Real night surveillance re-identification | About 53,239 images / 1,500 identities (unverified) | Not read | [AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/33142/35297) | New; unverified |
| LLVIP; KAIST | Ground-level night colour-thermal pedestrians | 15,488 pairs; 95k pairs | Non-commercial (earlier catalogue) | [LLVIP](https://ar5iv.labs.arxiv.org/html/2108.10831) | Earlier; evaluation only |

- RGBTDronePerson, VTUAV-det and VTSaR contain about 94.06%, 53.87% and 86.03% small persons respectively (search snippet from a 2025 Remote Sensing paper; not opened) — [MDPI](https://www.mdpi.com/2072-4292/17/19/3361).
- Non-commercial or restricted, as recorded in the earlier catalogue (`/root/swarm_dev/reports/Drone patrol datasets and papers.md`, which cites the LILA licence list and the project pages): NII-CU (CC BY-NC-SA 3.0; commercial use by contacting the authors), VTUAV, KAIST and LLVIP — [NII-CU project page](https://www.nii-cu-multispectral.org/).

### Inferences
- **Evaluation of a night colour verifier on real drone data:**
  - DroneRGBT's night pairs, if its licence permits: turn the points into small boxes.
  - WiSARD's night pairs.
  - RGBTDronePerson: check how many of its frames are at night before relying on it.
  - None reproduces 0.01-0.2 lux moonlight over an unlit site.
- **Prone and crouching pre-training or tests:** SARHuman is the only new item with a clear commercial licence (CC BY 4.0). Its 320×320 ground-level-style views make it an auxiliary set, not a substitute for simulator renders.
- **Colour identity:** no public dataset matches drone night crews. Use the simulator and replay logs (§5). NCC and LEVI are useful only to test whether a chosen colour normalisation stays stable under real night noise.

### Gaps
- Licences not verified: DroneRGBT, VTSaR, the 2025 Scientific Data infrared set, the Drone Thermal Video set, AVID, Night600 (none stated) and NightReID.
- VTSaR's size and source could not be confirmed.
- No public drone dataset at moonlight levels (0.01-0.2 lux, unlit) with colour and thermal pairs of crews was found.

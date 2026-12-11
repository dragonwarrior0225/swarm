# Separating and counting people in tight groups (low-resolution oblique thermal and night colour, small drone)

Searched 2026-12-08. Items already in the earlier catalogues are cited by their table numbers in `/root/swarm_dev/reports/Night group tracking datasets and papers.md` (P = Table 5, crowded detection and counting; R = Table 2, set-based tracking and counting) and in `/root/swarm_dev/reports/Drone patrol datasets and papers.md`. They are mentioned only where they remain the best answer. Unless a line says otherwise, every number below was measured on street-level colour pedestrians (CityPersons, CrowdHuman, ShanghaiTech and similar), not on 7-60 px thermal people.

**Metric reminder.** MR⁻² (also written MR) is the log-average miss rate over 10⁻² to 10⁰ false positives per image; lower is better ([R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)). It is the closest published proxy for "recall at a fixed, low false-positive rate". Plain "recall" counts all detections, whatever their score.

## 1. Crowd-aware detection for tiny, heavily overlapping people: NMS variants and training tricks

### Takeaway
Four set-level fixes that were not in the earlier catalogue have solid numbers:

- **CrowdDet:** one proposal predicts several boxes, trained with a set (EMD) loss and filtered by Set NMS.
- **R2NMS:** suppression decided on visible-region boxes.
- **Adaptive NMS and APD:** suppression thresholds that rise with predicted crowd density. APD is built on a centre-heatmap detector.
- **Repulsion loss:** a training-only loss.

These methods raise recall and AP by 1-5 points and recover most crowded pairs. CrowdDet found 96 of 108 crowded CityPersons people, against 64 for the baseline. However, the low-false-positive miss rate (MR⁻²) improves by only 0.6-3.7 points, and no method was tested on people below street-pedestrian size or in thermal images.

### Cited Findings

#### One peak, several boxes: CrowdDet (EMD loss + Set NMS)
- Chu, Zheng, Zhang, Sun, "Detection in Crowded Scenes: One Proposal, Multiple Predictions" (arXiv 2003.09163; usually cited as CVPR 2020, but the fetched page shows no venue). Each proposal predicts a set of K instances. The EMD loss matches the predicted set one-to-one to the ground-truth set. Set NMS stops boxes from the same proposal from suppressing each other but still removes duplicates from different proposals. An optional refinement module corrects likely false positives. — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
- CrowdHuman val, FPN-Res50 (AP / MR⁻² / JI): baseline 85.8 / 42.9 / 79.8; + multiple-instance prediction with EMD loss 87.4 / 42.8 / 80.8; + Set NMS 90.3 / 42.2 / 82.0; + refinement module 90.7 / 41.4 / 82.3. — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
- CityPersons val: MR⁻² 11.7 → 10.7, AP 95.2 → 96.1. Recall on crowded instances rose from 64 to 96 of 108. — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
- Crowded-instance recall on CrowdHuman: the text says 54.4% → 63.3%, but the table shows 64.9% → 74.6%. The source is internally inconsistent. — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
- COCO AP 37.5 → 38.5, with small-object AP unchanged (APS 23.0 in both). — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
- Cost: the authors call the method "almost cost-free" and say the extra branch brings "negligible extra cost". No timing is given. K is the only new hyper-parameter. The code is announced at github.com/megvii-model/CrowdDetection; its licence was not checked. — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)

#### Suppression on visible-region boxes: R2NMS
- Huang, Ge, Jie, Yoshie, "NMS by Representative Region: Towards Crowded Pedestrian Detection by Proposal Pairing" (arXiv 2003.12729; usually cited as CVPR 2020, but the fetched page shows no venue). Overlap for suppression is computed between visible-body boxes, against a low threshold, and the paired full-body box is removed with its visible box. PPFE fuses the full and visible proposal features. — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)
- CrowdHuman val, same PBM-mask model, standard NMS → R2NMS: MR 44.20 → 43.35, AP 85.60 → 89.29, recall 88.61 → 93.33. The concat variant goes from 88.28 to 93.10 recall. — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)
- CityPersons val, PBM mask model, without → with R2NMS: Reasonable 12.3 → 11.1, heavy occlusion 54.9 → 53.3. — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)
- R2NMS made MR worse for one model (NPM: 45.30 → 45.87). — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)
- No runtime is reported ("little extra computation") and no code link is given. — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)

#### Density-adaptive thresholds: Adaptive NMS and APD
- Liu, Huang, Wang, "Adaptive NMS: Refining Pedestrian Detection in a Crowd" (CVPR 2019 per the [search listing](https://ar5iv.arxiv.org/html/1904.03629); arXiv 1904.03629). An object's density is the maximum IoU between its ground-truth box and any other ground-truth box. The NMS threshold is N_M = max(N_t, d_M). — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629)
- CityPersons Reasonable: Faster R-CNN MR⁻² 14.5 → 12.9, recall 95.6 → 97.7, AP 93.8 → 95.3. One-stage RFB Net: MR⁻² 13.9 → 12.7, recall 95.6 → 97.4. — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629)
- CrowdHuman full body: FPN MR⁻² 52.35 → 49.73, recall 90.57 → 91.27, AP 83.07 → 84.71. RFB Net: 65.22 → 63.03, recall 94.13 → 94.77. — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629)
- The paper says the complexity equals that of greedy NMS. The density subnet is three convolution layers, and no runtime or parameter count is given. — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629)
- Zhang, Lin, Li, Chen, Zhu, Hu, Hoi, "Attribute-aware Pedestrian Detection in a Crowd" (APD; arXiv 1910.09188; the fetched page shows no venue). APD is built on CSP, a detector with centre, scale and offset heatmaps, and adds an "attribute map" head. The length of each embedding encodes density and its angle encodes diversity. The suppression threshold is raised to max(d, N_t) only for pairs of boxes whose diversity differs. — [APD](https://ar5iv.labs.arxiv.org/html/1910.09188)
- CrowdHuman full-body MR⁻²: 36.79 without attribute-aware NMS and 35.76 with it. CityPersons val: CSP 11.0 → APD 10.6 on Reasonable (ResNet-50), but Heavy got slightly worse, 49.3 → 49.8. With DLA-34: 8.8 / 46.6. Runtime is 0.12-0.16 s per 1024×2048 image on a GTX 1080Ti. No code link is given. — [APD](https://ar5iv.labs.arxiv.org/html/1910.09188)

#### Training-only fix: repulsion loss
- Wang, Xiao, Jiang, Shao, Sun, Shen, "Repulsion Loss: Detecting Pedestrians in a Crowd" (arXiv 1711.07752; usually cited as CVPR 2018, but the fetched page shows no venue). RepGT pushes a predicted box away from the neighbouring non-target ground truth, using IoG with a smoothed ln. RepBox pushes apart predictions assigned to different targets so that NMS is less likely to merge them. — [Repulsion Loss](https://ar5iv.labs.arxiv.org/html/1711.07752)
- CityPersons val MR⁻² at ×1 scale (Reasonable / Heavy / Partial / Bare):

  | Setting | Reasonable | Heavy | Partial | Bare |
  |---|---|---|---|---|
  | Baseline | 14.6 | 60.6 | 18.6 | 7.9 |
  | RepGT | 13.7 | 57.5 | 17.3 | 7.2 |
  | RepBox | 13.7 | 59.1 | 17.2 | 7.8 |
  | Both | 13.2 | 56.9 | 16.8 | 7.6 |

  — [Repulsion Loss](https://ar5iv.labs.arxiv.org/html/1711.07752)
- RepBox makes results less sensitive to the NMS threshold, with a 3.5-point gap to the baseline at threshold 0.35. A figure shows fewer predictions between adjacent people. Both terms are described only as training losses. — [Repulsion Loss](https://ar5iv.labs.arxiv.org/html/1711.07752)

#### Count-guided suppression
- DeepSetNet (arXiv 1611.08998) uses the predicted number of people in the scene to choose an adaptive NMS threshold for each image. This comes from the abstract snippet only. — [DeepSetNet](https://arxiv.org/pdf/1611.08998)
- Crowd Hat (CVPR 2023) predicts per-region NMS thresholds and keeps the top min(n̂, n_c) boxes. Numbers are in section 2. — [Crowd Hat](https://ar5iv.labs.arxiv.org/html/2308.16187)

#### Overlap measure for tiny boxes: NWD
- Wang, Xu, Yang, Yu, "A Normalized Gaussian Wasserstein Distance for Tiny Object Detection" (arXiv 2110.13389). Each box is modelled as a 2D Gaussian, and NWD = exp(−W₂/C), where C is set to the dataset's average absolute object size. — [NWD](https://ar5iv.labs.arxiv.org/html/2110.13389)
- AI-TOD, Faster R-CNN: the IoU baseline gives AP 11.1, AP50 26.5 and AP_t 7.8. Using NWD in label assignment gives AP 16.1, AP50 43.8 and AP_t 17.4. NWD in NMS gives AP 11.9 and NWD as the regression loss gives 12.1. — [NWD](https://ar5iv.labs.arxiv.org/html/2110.13389)
- Applied one module at a time, NWD-based NMS helped in the RPN (AP 11.1 → 11.9) but hurt in the R-CNN stage (11.1 → 10.8). — [NWD](https://ar5iv.labs.arxiv.org/html/2110.13389)
- The AI-TOD size bins appear as very tiny 2-8 px, tiny 8-16 px and small 16-32 px, but the page rendering was garbled. The code is at github.com/jwwangchn/NWD; its licence was not checked. — [NWD](https://ar5iv.labs.arxiv.org/html/2110.13389)

#### Second look at groups: density and cluster crops
- DMNet, "Density Map Guided Object Detection in Aerial Images" (Li et al., 2020), has three parts: a density-map generator, a cropping module and a detector. Its own contribution list calls it the first use of density maps in aerial detection. — [DMNet](https://arxiv.org/abs/2004.05520)
- Duan et al., "Coarse-grained Density Map Guided Object Detection in Aerial Images" (ICCV 2021 workshop), uses the density map to generate cluster regions and crops the image into them. — [CDMNet](https://openaccess.thecvf.com/content/ICCV2021W/VisDrone/papers/Duan_Coarse-Grained_Density_Map_Guided_Object_Detection_in_Aerial_Images_ICCVW_2021_paper.pdf)
- Meethal, Granger, Pedersoli, "Cascaded Zoom-in Detector for High Resolution Aerial Images" (CZ Det; CVPR 2023 EarthVision workshop). "Density crop" is trained as an extra class of the same detector. Crops kept at confidence 0.7, on average 1-3 per image, are up-scaled to a fixed size and detected again. — [CZ Det](https://ar5iv.labs.arxiv.org/html/2303.08747); [CVF PDF](https://openaccess.thecvf.com/content/CVPR2023W/EarthVision/papers/Meethal_Cascaded_Zoom-In_Detector_for_High_Resolution_Aerial_Images_CVPRW_2023_paper.pdf)
- VisDrone, ResNet-50 FPN without P2 (AP / AP50 / APs / FPS):

  | Setting | AP | AP50 | APs | FPS |
  |---|---|---|---|---|
  | Baseline | 29.48 | 51.68 | 22.33 | 26.31 |
  | Uniform crops (4 per image) | 30.68 | 54.44 | 22.91 | 12.30 |
  | Density crops (CZ) | 33.02 | 57.87 | 25.74 | 11.64 |

  No person-class AP is reported. The code is at github.com/akhilpm/DroneDetectron2; no licence is stated. — [CZ Det](https://ar5iv.labs.arxiv.org/html/2303.08747)
- A 2023 follow-up by the same group uses density crops in semi-supervised training and at inference. — [Density crop-guided SSOD](https://ar5iv.labs.arxiv.org/html/2308.05032)

#### Earlier items that remain among the best answers (brief)
- DeFCN (P3) is NMS-free; CrowdHuman recall went from 94.2 to 96.5. — [DeFCN](https://github.com/Megvii-BaseDetection/DeFCN)
- NOH-NMS (P12) added +5.1 recall. — [NOH-NMS](https://arxiv.org/abs/2007.13376)
- For centre-heatmap detectors, FIDTM (P24) uses sharp targets and LC-FCN (P25) a split loss; both keep adjacent peaks apart. — [FIDTM](https://arxiv.org/abs/2102.07925), [LC-FCN](https://arxiv.org/abs/1807.09856)
- The earlier catalogue also lists the CaSe count branch (P6), PedHunter occlusion augmentation (P5) and visibility-guided NMS (P14). — [CaSe](https://www.ecva.net/papers/eccv_2020/papers_ECCV/html/2678_ECCV_2020_paper.php)

#### Table 1.1. New items for this question

| Item | What it changes | Best reported gain | Inference cost as reported | Code; licence |
|---|---|---|---|---|
| CrowdDet (EMD + Set NMS) | K boxes per proposal; siblings never suppress each other | CrowdHuman AP 85.8 → 90.7; CityPersons crowded recall 64 → 96 of 108 | "Negligible" | megvii-model/CrowdDetection; not checked |
| R2NMS | Suppression on visible-box overlap | CrowdHuman recall 88.61 → 93.33, AP 85.60 → 89.29 | "Little extra" | None |
| Adaptive NMS | Per-box threshold max(N_t, density) | CityPersons recall 95.6 → 97.7; CrowdHuman MR⁻² −2.62 | Same as greedy NMS | Not given |
| APD | Density/diversity map on a centre-heatmap detector | CrowdHuman MR⁻² 36.79 → 35.76 | One extra head | None |
| Repulsion loss | Training loss only | CityPersons Heavy MR⁻² 60.6 → 56.9 | None at inference (training loss) | Not checked |
| NWD | Gaussian distance instead of IoU | AI-TOD AP_t 7.8 → 17.4 (assignment); NMS mixed | None | jwwangchn/NWD; not checked |
| CZ Det | Second pass on detected group crops | VisDrone APs 22.33 → 25.74 | Throughput 26.31 → 11.64 FPS | akhilpm/DroneDetectron2; not stated |
| DeepSetNet | Predicted count sets the NMS threshold | Not read | Not read | Not checked |

### Inferences
- **Why merges happen in this geometry (computed here, not taken from a paper).**
  - From 18-20 m altitude at 45-110 m range, the camera looks 9-24° below horizontal (atan 18/110 = 9.3°; atan 20/45 = 24.0°).
  - Take two people 1-2 m apart along the line of sight, with a standing height h of 1.75 m. In the image, the farther one is shifted up by only about (d/h)·tan(depression), which is 0.09-0.51 of a person's height. The nearer body therefore covers 49-91% of the farther one.
  - The same pair standing side by side would be 0.57-1.14 person-heights apart: 4-8 px for a 7 px person and 6-11 px for a 10 px person. That is 1-3 cells of a stride-4 heatmap, which a 3×3 max-pool peak picker can merge.
  - Pairs lined up in depth are therefore the core case. They need either a head that emits two boxes from one peak or a second view (section 3).
- **How each method maps onto the existing centre-heatmap detector.** Costs below are estimates that assume a stride-4 output on a 640×512 frame (160×128 cells) and 64-channel features.
  1. **CrowdDet-style K boxes per peak (K = 2, perhaps 3).** Add K × (4 box + 1 score) output channels. The target is the K simulator people whose centres lie nearest the peak, and the loss is the minimum over the K! matchings (EMD). Post-processing uses Set NMS: boxes from the same peak never suppress each other.
     - Cost: a 1×1 convolution from 64 to 10 channels over 20,480 cells is about 13 M multiply-adds, roughly 0.5-2 ms on two cores. The head can also be evaluated only at the top-N peaks after the backbone, which costs microseconds. The NMS change is negligible.
     - This is the most direct published fix for "one merged box".
  2. **R2NMS-style visible boxes.** The simulator can render each person's visible-pixel box for free. Add 4 channels, suppress on visible-box overlap with a low threshold, and report the full box. Of the published variants, this gave the largest recall gain from an NMS change alone (+4.7 points). It targets the depth-aligned pair whose rear member shows only head and shoulders.
  3. **Adaptive NMS / APD density channel.** One channel, whose target is each person's maximum IoU with any other person's full box, and the threshold becomes max(N_t, d). This is the cheapest option but gives the smallest recall gains (+0.6 to +2.1 points).
  4. **Repulsion loss on the box head.** It costs nothing at inference and has the best evidence of these four on heavy occlusion (Heavy MR⁻² −3.7).
  5. **NWD instead of IoU wherever two small boxes are compared** (suppression among the K boxes, track gating). For two 8×8 px boxes, a 2 px shift gives IoU 0.60 and a 4 px shift gives 0.33, so one pixel of jitter moves IoU across common thresholds (arithmetic). NWD changes smoothly with the shift. The paper's evidence is strong for label assignment (+5.0 AP) but mixed for NMS.
  6. **Cluster zoom (CZ Det) is the costliest option.** A second pass more than halved VisDrone throughput. Here it would run only on boxes flagged as possible merges (by a count or density channel). A 96×96 px crop up-scaled 2× is about 11% of a full frame's pixels per group (estimate).
- **Operating-point warning.** In these papers, AP and recall gains (2-5 points) are larger than MR⁻² gains (0.6-0.85 points for Set NMS and R2NMS), so most recovered people come back at moderate scores. Here a false alarm costs as much as a miss. The second box of a merged pair should therefore be gated by a count estimate (section 2), not by lowering the score threshold.
- **Suggested order:**
  1. Repulsion loss plus a K-box head with Set NMS, trained on simulator crews.
  2. A visible-box channel with visible-box suppression.
  3. A per-peak count channel that decides how many of the K boxes to report.
  4. A density threshold, only if duplicates remain.
  5. Cluster zoom, only if budget remains.
- **Moonlit nights.** When the colour camera shows the crew, it can feed the same count and box heads as a second input. This is untested here, and the earlier catalogue's late-fusion items (P48) are the closest evidence.

### Gaps
- None of these methods has been tested on people under street-pedestrian size or in thermal imagery. All the numbers come from CityPersons, CrowdHuman, COCO, VisDrone or AI-TOD colour images. The earlier catalogue reached the same conclusion for its items.
- Not checked this round: Bi-box regression (ECCV 2018), MGAN (ICCV 2019), the OR-CNN aggregation loss (ECCV 2018; it appears only as a companion in the Adaptive NMS tables), JointDet head-body detection (AAAI 2020), RFLA (ECCV 2022), Iter-E2EDet (CVPR 2022) and PSRR-MaxpoolNMS (CVPR 2021).
- The venues of CrowdDet, R2NMS, Repulsion Loss and APD were not shown on the pages fetched.
- The licences of the CrowdDetection, NWD and DroneDetectron2 code were not checked. R2NMS and APD give no code link.
- The DeepSetNet result was read only from an abstract snippet.
- No paper reports CPU or ONNX timings for any of these NMS variants.

## 2. Count heads: "how many people are in this box or region" at tiny scale

### Takeaway
Small-number counting is easy for one object and gets much harder at two to four. The best CNN subitizer scored AP 93.8 for one object, 77.4 for two and 64.3 for three, and its errors fall into the neighbouring class.

Combining a count with detection helps:

- Capping a detector at the predicted count raised salient-object F-measure from 75.7 to 79.5.
- Crowd Hat keeps the top min(n̂, n_c) boxes and predicts per-region NMS thresholds. It cut ShanghaiTech B MAE from 9.1 to 5.7 for a point detector, at about 1.6 M extra parameters and 1-14% extra time.

Point- and instance-map methods keep adjacent people apart but lose tiny heads (12% recall for heads under 10 px²). Tiny thermal counting has been shown only on 8×8 and 32×24 ceiling sensors with 0-5 people, where 83% balanced accuracy came from models under 10 kB. No study measures 2-5 people at 10-40 px in oblique thermal views.

### Cited Findings

#### Small-number counting (subitizing)
- Zhang, Ma, Sameki, Sclaroff, Betke, Lin, Shen, Price, Měch, "Salient Object Subitizing" (IJCV version; arXiv 1607.07525). The count classes are 0, 1, 2, 3 and 4+. — [SOS](https://ar5iv.labs.arxiv.org/html/1607.07525)
- Best CNN (synthetic pre-training, then real fine-tuning), AP per class: 0: 93.5, 1: 93.8, 2: 77.4, 3: 64.3, 4+: 73.0; mean 80.4. Errors mostly go to a neighbouring class. Individual annotators agreed with the crowd-sourced labels 90-92% of the time. — [SOS](https://ar5iv.labs.arxiv.org/html/1607.07525)
- Synthetic data: the authors rendered 5,000 synthetic images for each count from 1 to 4 (20K in total).
  - Training on synthetic images alone reached 54.0 mAP.
  - Synthetic pre-training lifted mAP from 78.6 to 80.4, about +6 AP for class 3.
  - With 25% of the real data, synthetic data raised mAP from 71.6 to 76.3.
  - Simply mixing synthetic and real images (77.8) did not beat real-only training.

  — [SOS](https://ar5iv.labs.arxiv.org/html/1607.07525)
- Count as a detection prior: limiting a salient-object detector to the predicted count N raised F-measure from 75.7 to 79.5; the ground-truth count gave 82.8. Counting by detection was about 30 points worse than subitizing for classes 0 and 4+. — [SOS](https://ar5iv.labs.arxiv.org/html/1607.07525)

#### A count head that controls box selection: Crowd Hat
- Wu and Yang, "Boosting Detection in Crowd Analysis via Underutilized Output Features" (CVPR 2023; arXiv 2308.16187). — [Crowd Hat abstract](https://arxiv.org/abs/2308.16187)
- Inputs: only the detector's own output box areas and confidences, plus proposal areas and confidences for two-stage detectors. These are compressed into 64×64 matrices and 256-bin histograms and encoded by small 2D and 1D CNNs. Local features come from 4 × 4 = 16 patches. — [Crowd Hat full text](https://ar5iv.labs.arxiv.org/html/2308.16187)
- Outputs: a count decoder regresses a global count, and an NMS decoder predicts a per-region NMS threshold. The final output keeps the min(n̂, n_c) highest-confidence boxes ("decouple-then-align"). Region-wise counts are not predicted. — [Crowd Hat full text](https://ar5iv.labs.arxiv.org/html/2308.16187)
- Counting MAE, without → with Crowd Hat:

  | Detector | ShanghaiTech B | ShanghaiTech A |
  |---|---|---|
  | PSDNN | 9.1 → 5.7 | 70.2 → 51.2 |
  | LSC-CNN | 8.1 → 7.1 | not extracted |
  | SDNet | 7.8 → 6.5 | not extracted |

  Localisation F1 on NWPU for PSDNN went from 53.7 to 78.2, and WIDER-Face Hard AP for PSDNN from 39.6 to 66.5. — [Crowd Hat full text](https://ar5iv.labs.arxiv.org/html/2308.16187)
- Cost: model size rose by about 1.63 "M" (LSC-CNN 35.08 → 36.71; the extract does not say whether the unit is parameters or megabytes). Time rose 1.0-14.1% (PSDNN 14.35 → 16.38 s per 100 images). There are no CrowdHuman results and no code link, only a project page. — [Crowd Hat full text](https://ar5iv.labs.arxiv.org/html/2308.16187); [project page](https://fredfyyang.github.io/Crowd-Hat/)

#### Point and instance maps that keep adjacent people apart
- **IIM:** Gao, Han, Wang, Yuan, Li, "Learning Independent Instance Maps for Crowd Localization" (arXiv 2012.04164).
  - A learnable per-pixel threshold binarises a confidence map so that each person is one 4-connected component. Boxes and centres are read off the components.
  - Labels are made by shrinking overlapping ground-truth boxes until they are separated by more than a quarter of their width or height.

  — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
- NWPU-Crowd test F1 / precision / recall: HRNet with box labels 76.2 / 81.3 / 71.7; VGG-16 with point labels 73.2 / 77.9 / 69.2. FDST F1 is 95.5. — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
- Recall by head size: 12.0% for the smallest bin (10⁰-10¹), 46.0% for 10¹-10², 73.2% for 10²-10³ and 85.5% for 10³-10⁴. These are read here as NWPU-Crowd's head-box area classes in px². — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
- Backbones are VGG-16 with FPN or HRNet-W48. Parameters and speed are not stated. The code is at github.com/taohan10200/IIM; no licence is stated. — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
- **TopoCount:** Abousamra, Hoai, Samaras, Chen, "Localization in the Crowd with Topological Constraints" (AAAI 2021). A persistent-homology loss keeps exactly c salient modes in a patch with c people, which discourages both merged and phantom dots. The output is a thresholded likelihood map, and each connected component is one person. — [TopoCount](https://ar5iv.labs.arxiv.org/html/2012.12482)
- UCF-QNRF localisation precision / recall / F: 81.77 / 78.96 / 80.34, against 74.62 / 73.50 / 74.06 for LSC-CNN. On ShanghaiTech A, GAME(3) went from 122 (BCE) to 114 (DICE) to 104 (DICE + persistence). — [TopoCount](https://ar5iv.labs.arxiv.org/html/2012.12482)
- TopoCount is a VGG-16 U-Net with about 15 M parameters. The persistence loss and patch tiling are used only in training. The code is at github.com/TopoXLab/TopoCount. — [TopoCount](https://ar5iv.labs.arxiv.org/html/2012.12482)

#### Tiny thermal counting of 0-5 people
- **LINAIGE:** Xie, Daghero, Chen, Castellano, Gandolfi, Calimera, Macii, Poncino, Jahier Pagliari, "Efficient Deep Learning Models for Privacy-preserving People Counting on Low-resolution Infrared Arrays" (IEEE copyright 2023). The data come from an 8×8 Grid-EYE sensor at 10 fps, mounted on the ceiling: 25,110 frames with 0-3 people. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059)
- Best balanced accuracy is 82.70% (float CNN-LSTM over 3 frames) and 82.17% (8-bit majority vote over 5 frames), against 42.77% for the earlier baseline. The Pareto-optimal models have 0.4k-2.4k parameters and take 0.41-9.28 kB. They run in 1.10-7.74 ms on an 80 MHz STM32L4 microcontroller. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059)
- A single-frame 8-bit model scored 62.88%, a 3-frame multi-channel model 77.08% and a 5-frame majority vote 82.17%. The architectures differ, so these comparisons are confounded. Per-count accuracy is not reported. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059)
- **Thermo Presence:** Kraft, Aszkowski, Pieczyński, Fularz, "Low-Cost Thermal Camera-Based Counting Occupancy Meter Facilitating Energy Saving in Smart Buildings" (Energies 14(15):4542, 2021). It has 24×32 thermal frames, 13,644 in total (8,472 / 2,825 / 2,347), with 0-5 people per frame, person-centre labels and a U-Net-like density network with few parameters. The repository is MIT-licensed. No counting accuracy appears on the repository page. — [repository](https://github.com/PUTvision/thermo-presence); [PP-RAI 2022 paper](https://wydawnictwo.umg.edu.pl/pp-rai2022/pdfs/11_pp-rai-2022-094.pdf)

#### Earlier items (brief)
- The earlier catalogue lists the CaSe per-proposal count branch (P6), Count-ception (P26), DM-Count (P29), PET (P34), APGCC (P35) and LCDnet (P38). P2PNet (P23) is too large because its VGG front end is about 59 MB. — [P2PNet](https://arxiv.org/abs/2107.12746)

### Inferences
- **Count bodies, not heads, at this scale.** IIM's recall collapses for heads under about 10 px², and at the far end of the patrol a head is only a few pixels.
- **Count head as a classifier.** It should predict {1, 2, 3, 4, 5+} from a crop around each candidate group, rescaled to the expected person size for its range, and be trained on simulator renders of crews.
  - Expect the SOS pattern: near-perfect at 1, weaker at 2-3, with errors to neighbouring counts.
  - Use the output as a likelihood, with a confusion matrix measured in the simulator by range and overlap, for the crew bookkeeping and the multi-frame fusion of section 3. Do not treat it as a hard number.
- **Use the count to choose how many boxes to report.** Report as many of the K per-peak boxes as the count says, following Crowd Hat's min(n̂, n_c) rule. SOS shows that capping detections at a predicted count helps even with an imperfect counter (F-measure +3.8).
- **Classification suits small counts better than density sums.** For 2-5 people a density sum must be rounded, while a classifier gives a probability for each count directly (reasoning, no source).
- **Cost estimates.**
  - A Crowd-Hat-style head works only on histograms of the detector's own outputs and needs no image. The published 1.63 M size (about 6.5 MB at 32-bit if the unit is parameters) is far more than 64×64 and 256-bin inputs need; a version with 10-50k parameters seems plausible (estimate).
  - A LINAIGE-sized classifier (at most 2.4k parameters) reached 83% balanced accuracy on 8×8 inputs. A 32×32 or 48×48 crop with 2-5 people will need more: tens to hundreds of thousands of parameters, still under 1 MB and about 1-3 ms per crop on two cores (estimate).

### Gaps
- No paper reports count accuracy for 2-5 people at 10-40 px in oblique aerial or thermal imagery. The closest evidence comes from three settings: subitizing on photographs with large salient objects, ceiling-mounted 8×8 and 32×24 thermal sensors where people fill the frame, and crowd benchmarks with hundreds of people per image.
- Class-agnostic counting (FamNet, CounTR, LOCA, CACViT, DAVE, GeCo, CountGD) was not checked this round. Their model sizes and behaviour on 2-5 tiny objects are unverified.
- Crowd Hat's performance on CrowdHuman or thermal data is unknown, and no code was found.
- The LINAIGE data licence is not stated on the pages read.
- The source of the "IEEE IoT Journal" venue for LINAIGE is a search summary only.

## 3. Multi-frame counting with a moving camera

### Takeaway
The temporal evidence is strong and costs almost nothing at inference:

- **People conservation between frames** cut count error by 11-37% in the cited people-flow ablations (FDST 2.44 → 2.17 MAE; CrowdFlow 124.3 → 97.8).
- **On a moving drone,** using the drone's altitude and pitch plus temporal constraints cut head-plane count error from 29.2 to 11.9 MAE.
- **In thermal occupancy counting,** one system counts only in stable periods, treats border crossings as the only count changes, and settles the counts with a graph search (51,000 frames).

For 2-5-person crews, the matching design is a per-crew count belief that is updated over frames and allowed to change only at entry and exit events. Splitting a pair lined up in depth also needs views about 15-30° apart.

### Cited Findings
- **Drone counting with geometry and temporal constraints.** Liu, Lis, Salzmann, Fua, "Geometric and Physical Constraints for Drone-Based Head Plane Crowd Density Estimation" (arXiv 1803.08805; the page shows no venue).
  - Geometry: the drone's reported altitude and pitch give an image-to-head-plane homography and a per-pixel scale map, which is fed to the network as a fourth input channel.
  - Temporal constraint: a soft penalty that keeps a head-plane block's count at t1 below the summed counts of its neighbourhood at t0 and at t2.

  — [Liu et al. 2018](https://ar5iv.labs.arxiv.org/html/1803.08805)
- On their moving-drone Campus sequence (6 minutes, 90 annotated frames, 54-301 people), head-plane MAE went from 29.2 without geometry to 20.1 with geometry and 11.9 with geometry plus temporal constraints (frame interval 1). For comparison, CSRNet scored 50.1 and MCNN 23.5. The Campus set is not released, and no code or runtime is given. — [Liu et al. 2018](https://ar5iv.labs.arxiv.org/html/1803.08805)
- **People flows.** Liu, Salzmann, Fua, "Estimating People Flows to Better Count Them in Crowded Scenes" (arXiv 1911.10782; the fetched page shows no venue).
  - The network predicts flows between neighbouring grid cells of consecutive frames.
  - The training loss imposes people conservation (inflow = count = outflow) and forward-backward consistency.
  - The count is the sum of the predicted flows.

  — [People flows](https://ar5iv.labs.arxiv.org/html/1911.10782)
- MAE, single-frame CAN → flows with both constraints: CrowdFlow 124.3 → 97.8, FDST 2.44 → 2.17, UCSD 0.98 → 0.86, Venice 23.5 → 15.0. Conservation alone gives part of the CrowdFlow gain (113.3). The weaker constraint from earlier work gives 121.2. CrowdFlow includes moving-camera sequences; drones appear only as future work. No code link is given. — [People flows](https://ar5iv.labs.arxiv.org/html/1911.10782)
- **Thermal occupancy counting.** Gade, Jørgensen, Moeslund, "Long-Term Occupancy Analysis Using Graph-Based Optimisation in Thermal Imagery" (CVPR 2013).
  - People are counted only in "stable periods" with no activity near the borders, and each count adds to a weighted histogram.
  - Local tracking identifies border crossings.
  - After the sequence, a probabilistic graph search estimates the count in every period.
  - The system was tested on 51,000 thermal frames from sports arenas.

  This comes from the abstract via the search listing. The full text could not be read (403 and an unparsable PDF), so its accuracy numbers are unverified. — [CVF abstract page](https://openaccess.thecvf.com/content_cvpr_2013/html/Gade_Long-Term_Occupancy_Analysis_2013_CVPR_paper.html); [mlanthology](https://mlanthology.org/cvpr/2013/gade2013cvpr-longterm)
- The same group's 2012 precursor binarised thermal images with a maximum-entropy automatic threshold (search summary). — [VISAPP 2012 PDF](https://vbn.aau.dk/ws/files/62430100/VISAPP.pdf)
- A 2018 follow-up uses the counts as constraints to improve offline multi-person tracking in team sports (search summary). — [IPSJ CVA 2018](https://ipsjcva.springeropen.com/track/pdf/10.1186/s41074-017-0038-z)
- **LINAIGE temporal variants (thermal).** A 5-frame majority vote reached 82.17% balanced accuracy against 62.88% for a single-frame model; the architectures differ, so the comparison is confounded. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059)
- **Multi-view ground-plane detection.** Hou, Zheng, Gould, "Multiview Detection with Feature Perspective Transformation" (MVDet, ECCV 2020), projects the feature maps of several views onto the ground plane. Large-kernel convolutions then find detection peaks there. It reached 88.2% MODA on Wildtrack, 14.1 points above the prior best, and the authors released the synthetic MultiviewX set. — [MVDet](https://arxiv.org/abs/2007.07247); [code](https://github.com/hou-yz/MVDet)
- **Moving-drone video counting.** Fan et al. (2025) argue that tracking-then-counting breaks down in dense crowds seen from a fast-moving drone, and use cross-frame attention instead. The follow-up MovingDroneCrowd++ (2026) reports 47.4% lower counting error than its baselines; this is from a search summary and was not opened. Both datasets are already in the earlier catalogue. — [MovingDroneCrowd](https://arxiv.org/html/2503.10701v2); [MovingDroneCrowd++](https://arxiv.org/html/2601.12500)
- **Earlier items (brief):** head-count conservation through merges and splits (R50), stereo thermal cluster counts from 30-40 frames (R51), reprojection of counted objects (R76), DR.VIC and CGNet inflow counting (Drone patrol catalogue, Table 8) and PHD/CPHD cardinality (R1-R2).

### Inferences
- **Viewpoint needed to split a depth pair (computed).** To open a 0.5 m sideways gap (about one body width) between two people standing d m apart along the line of sight, the line of sight must turn by asin(0.5/d): 30° for 1 m, 19.5° for 1.5 m and 14.5° for 2 m. At 80 m range that takes about 21-46 m of sideways drone travel (80·tan θ). Frames taken from nearly the same bearing are not independent evidence.
- **Recommended estimator: a count belief per crew** over n = 1..5.
  - Update it each frame with P(observed count c | n, range bin, bearing or overlap bin), measured from simulator renders.
  - Allow transitions only at events: entry through the hole, someone leaving view, someone running. This is the Gade et al. structure of stable periods and border events.
  - This beats "maximum over frames". The maximum is pushed upward by any single false split and is still only a lower bound while people stay merged. The belief handles both cases (reasoning). The banded confusion seen in SOS supports this likelihood model.
- **Ground-plane voting while the crew is frozen.** When people stand still after hearing the drone, per-frame detections can be projected to the ground plane with the drone's pose and accumulated across frames. The count is the number of persistent ground-plane clusters. This is a post-processing version of MVDet and of the head-plane mapping above, needs no network, and costs microseconds per frame.
- **Conservation as a hard rule for crew bookkeeping.** A crew's count cannot rise except at the entry point or through a new arrival. Conservation constraints gave 11-37% lower count error in the people-flow ablations above.
- **Cost.** All of the above is bookkeeping, well under 1 ms per frame.

### Gaps
- No paper was found that measures multi-frame counting of 2-5-person groups from a moving thermal drone. Liu et al.'s Campus set has 54-301 people per frame and is not released, and Gade et al.'s accuracy numbers were not read.
- No source reports how many frames or how wide a spread of views is needed to reach a given count accuracy.

## 4. Small (<5 MB) CPU implementations and simple recipes for training on simulator renders

### Takeaway
Most useful pieces are either training-only losses (repulsion, the set/EMD loss, the topological persistence loss, NWD label assignment) or a few extra output channels on the existing detector (K boxes, visible box, density, count). Those add kilobytes and well under a millisecond. The only separate models worth adding are:

- **A tiny group-crop count/split model.** LINAIGE-class nets have 0.4-2.4k parameters and take under 10 kB.
- **Optionally, a second detector pass on group crops.** CZ Det more than halved throughput when it ran on every image.

The simulation recipes are simple. Pre-training on synthetic data and fine-tuning on real data works best when real data exist (SOS +1.8 mAP; GCC ShanghaiTech B 9.4 → 7.6 MAE). Synthetic-only training shows a domain gap (GCC 22.8 MAE).

### Cited Findings
- **No inference cost (training only):**
  - Repulsion terms are described only as training losses. — [Repulsion Loss](https://ar5iv.labs.arxiv.org/html/1711.07752)
  - TopoCount's persistence loss and patch tiling are used in training only. — [TopoCount](https://ar5iv.labs.arxiv.org/html/2012.12482)
  - CrowdDet's EMD branch brings "negligible extra cost". — [CrowdDet](https://ar5iv.labs.arxiv.org/html/2003.09163)
  - NWD in label assignment changes only training. — [NWD](https://ar5iv.labs.arxiv.org/html/2110.13389)
- **Same cost as greedy NMS:** Adaptive NMS has the same complexity as greedy and soft NMS. — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629). R2NMS adds "little extra computation". — [R2NMS](https://ar5iv.labs.arxiv.org/html/2003.12729)
- **Crowd Hat:** about +1.63 "M" (unit unclear) and +1.0-14.1% time. — [Crowd Hat full text](https://ar5iv.labs.arxiv.org/html/2308.16187)
- **LINAIGE:** 0.4k-2.4k parameters, 0.41-9.28 kB, 1.10-7.74 ms per inference on an 80 MHz STM32L4. Eight-bit quantisation raised balanced accuracy on most models. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059)
- **CZ Det:** the same detector is reused, but throughput fell from 26.31 to 11.64 FPS on VisDrone (ResNet-50 FPN). — [CZ Det](https://ar5iv.labs.arxiv.org/html/2303.08747)
- **StarDist:** BSD-3-Clause.
  - Each pixel predicts an object probability and the distances to the object boundary along a fixed set of rays; NMS of the resulting polygons gives the final objects. It was designed to separate touching cells.
  - The C++ part uses OpenMP on multiple CPU cores, and the models are TensorFlow. ONNX export, model size and the number of rays are not stated.
  - Papers: MICCAI 2018 and WACV 2020.

  — [StarDist](https://github.com/stardist/stardist)
- **Too large as published:**
  - TopoCount: about 15 M parameters. — [TopoCount](https://ar5iv.labs.arxiv.org/html/2012.12482)
  - IIM: VGG-16 or HRNet-W48 backbones. — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
  - P2PNet: about 59 MB (earlier catalogue P23).
- **Light head detector (unverified):** an Indonesian thesis reports MobileNetV2 and ShuffleNetV2 head detectors with 8-bit post-training quantisation running above 15 FPS on CPU, against under 1 FPS for the VGG baseline. Its peer-review status is unknown. — [UGM thesis](https://etd.repository.ugm.ac.id/home/detail_pencarian_downloadfiles/1579373)
- **RepSFNet (AVSS 2025):** a density counter with re-parameterised large kernels that claims up to 34% lower latency. The abstract gives no hardware, MAE or size. — [RepSFNet](https://arxiv.org/abs/2601.20369)

#### Synthetic-data recipes
- **SOS:** 5,000 rendered images per count. Pre-training on synthetic images and fine-tuning on real ones works best; mixing the two did not beat real-only training. — [SOS](https://ar5iv.labs.arxiv.org/html/1607.07525)
- **GCC:** Wang, Gao, Lin, Yuan, "Learning from Synthetic Data for Crowd Counting in the Wild" (arXiv 1903.03303; the page shows no venue). It has 15,212 GTA5 frames at 1080×1920 with 7,625,843 heads labelled automatically from the rendering stencil. — [GCC](https://ar5iv.labs.arxiv.org/html/1903.03303)

  | Model and training | ShanghaiTech B MAE |
  |---|---|
  | MCNN, real data only | 26.3 |
  | MCNN, GCC pre-training | 18.8 |
  | SFCN, real data only | 9.4 |
  | SFCN, GCC pre-training | 7.6 |
  | GCC only, no adaptation | 22.8 |
  | GCC only, SE CycleGAN adaptation | 19.9 |

  — [GCC](https://ar5iv.labs.arxiv.org/html/1903.03303)
- **Group labels from boxes (CZ Det):** "density crop" labels are made by expanding ground-truth boxes by σ pixels (20 px used) and merging overlapping ones (2 iterations, small overlap threshold, maximum size π). — [CZ Det](https://ar5iv.labs.arxiv.org/html/2303.08747)
- **Instance-map labels (IIM):** overlapping boxes are shrunk until they are separated by more than a quarter of their width or height. — [IIM](https://ar5iv.labs.arxiv.org/html/2012.04164)
- **Density target (Adaptive NMS):** each box's maximum IoU with any other ground-truth box. — [Adaptive NMS](https://ar5iv.labs.arxiv.org/html/1904.03629)

### Inferences
- **Budget arithmetic.** 5 MB is about 1.25 M parameters at 32-bit or about 5 M at 8-bit.
- **Minimal package (estimates):**
  - About 15 extra output channels on the existing detector (K = 2 boxes and scores, a visible box, density and count): under 50 kB and under 1-2 ms.
  - A group-crop count/split model of about 50-200k parameters (under 1 MB), run only on flagged groups at about 1-3 ms each.
  - A count belief and ground-plane voting in the tracker, with no model at all.
- **Simulator label recipe.**
  - Render per-person identity masks. From them derive the full box, visible box, visible fraction and each person's maximum IoU with others (the density target).
  - Derive the set of ground-truth people around each peak (the K-box targets) and group crops with their true counts.
  - Over-sample crews of 3-5 in tight formations and pairs lined up in depth at 9-24° depression.
  - Cover frozen, crouched and lying poses across the full 45-110 m range.
  - Keep single people and warm distractors in the mix so that the count head learns "1".
- **Domain gap.** If evaluation runs in the same simulator, the GCC-style synthetic-to-real gap does not apply. If real footage matters, pre-train on renders and fine-tune on whatever real crops exist (the SOS and GCC pattern).

### Gaps
- No ONNX or CPU timings were found for any crowd-NMS variant or crowd-localisation head.
- StarDist's model size and ONNX export are unverified, and it has not been shown on people.
- The thesis claim about CPU head detectors is unverified.

## 5. Datasets with tight groups of small people in thermal or aerial views

### Takeaway
No public dataset was found with oblique drone thermal views of 2-5-person groups that carries instance boxes and counts under a commercial licence. The only commercially usable thermal counting set found is Thermo Presence (MIT): 32×24 ceiling views with 0-5 people. The other sets found here are either restricted or poor matches:

- LINAIGE: 8×8 with 0-3 people; licence not stated.
- GCC: synthetic, and limited to non-commercial use by the game's modding terms.
- MultiviewX: synthetic multi-view; licence not checked.
- BU-TIV: thermal, but its counting labels are for bats.

The simulator remains the only source of crews with identities in this geometry.

### Cited Findings
- **Thermo Presence:** MIT licence; 24×32 thermal; 13,644 frames; 0-5 people per frame; HDF files with person positions. — [repository](https://github.com/PUTvision/thermo-presence)
- **LINAIGE:** 8×8 Grid-EYE on the ceiling; 25,110 frames; 0-3 people (frames with more than 3, 0.66% of the total, were removed). Hosted on Kaggle (francescodaghero/linaige); no licence stated on the pages read. — [LINAIGE paper](https://ar5iv.labs.arxiv.org/html/2304.06059); [Kaggle](https://www.kaggle.com/datasets/francescodaghero/linaige). A 2024 paper calls it the largest public 8×8 infrared people-counting set. — [HW-SW optimisation paper](https://arxiv.org/pdf/2402.01226)
- **GCC (synthetic counting):** 15,212 images with 7.6 M people. Project page: gjy3035.github.io/GCC-CL. The paper notes that the game's publisher allows mods "for noncommercial or personal use". — [GCC](https://ar5iv.labs.arxiv.org/html/1903.03303)
- **MultiviewX:** a synthetic multi-view pedestrian set released with MVDet; licence not checked. — [MVDet](https://arxiv.org/abs/2007.07247)
- **BU-TIV:** Wu, Fuller, Theriault, Betke (CVPR 2014 workshops / PBVS). A thermal video benchmark for detection, counting and tracking. Its counting tasks target bats, though pedestrian sequences exist. Licence not checked. — [BU-TIV page](https://csr.bu.edu/BU-TIV/BUTIV.html); [CVF](https://openaccess.thecvf.com/content_cvpr_workshops_2014/W04/html/Wu_A_Thermal_Infrared_2014_CVPR_paper.html)
- **Gade et al. thermal counting data:** formatted as [timestamp] [number of people inside ROI] (search summary); not opened; licence not checked. — [mlanthology](https://mlanthology.org/cvpr/2013/gade2013cvpr-longterm)
- **DroneRGBT (ACCV 2020):** about 3,600 colour-thermal drone pairs with head points, presented by its authors as the first RGB-T crowd-counting benchmark. Already in the earlier catalogue. — [DroneRGBT paper](https://openaccess.thecvf.com/content/ACCV2020/papers/Peng_RGB-T_Crowd_Counting_from_Drone_A_Benchmark_and_MMCCN_Network_ACCV_2020_paper.pdf)
- **GAIIC2:** colour-thermal pairs from a 2024 competition, 2,807 pairs; annotation type unknown. Seen only in a search summary pointing to a 2025 paper; unverified. — [arXiv 2505.06937](https://arxiv.org/pdf/2505.06937)
- **Liu et al. Campus:** a moving-drone counting sequence that is not released. — [Liu et al. 2018](https://ar5iv.labs.arxiv.org/html/1803.08805)
- **Earlier catalogue sets that remain the closest drone-thermal sources:**
  - RGBTDronePerson: person, rider and crowd classes, most instances under 20 px, CC BY 4.0.
  - MONET: thermal with identities and an occlusion flag, CC BY 4.0.
  - NII-CU: occlusion flags; non-commercial.
  - Also: HIT-UAV, BIRDSAI, WiSARD, TinyPerson, DroneCrowd, MovingDroneCrowd, UP-COUNT.

  See `/root/swarm_dev/reports/Drone patrol datasets and papers.md`, Table 1, and the [RGBTDronePerson page](https://nnnnerd.github.io/RGBTDronePerson/).

### Inferences
- **Training data comes from the simulator.** Public sets serve only as sanity checks. Thermo Presence (MIT) can test whether a small count classifier works on low-resolution thermal blobs, although its ceiling view and room scale differ from the patrol.
- **Testing merge handling on real data.** RGBTDronePerson's "crowd" class and MONET's occlusion flags, both CC BY 4.0, are the closest commercially usable drone-thermal sources (from the earlier catalogue).

### Gaps
- No public dataset combines 2-5-person groups at 45-110 m, an oblique drone thermal view, instance boxes and counts.
- Licences are unverified for the LINAIGE data, MultiviewX, BU-TIV, GAIIC2 and the Gade et al. data. GCC is non-commercial under the game's terms.
- Whether RGBTDronePerson's "crowd" boxes carry a person count was not checked.

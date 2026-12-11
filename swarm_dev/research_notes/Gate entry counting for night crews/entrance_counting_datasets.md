# Public datasets for gate/doorway crossing counting, small thermal groups and motion-only association (catalogue of NEW items, checked 2026-12-08)

Scope. This catalogue lists only items, or facts, that are not in the earlier notes: `Night group tracking datasets and papers/tracking_id_datasets.md`, `Drone patrol datasets and papers/detection_datasets.md`, `reid_datasets_and_methods.md`, `tracking_and_counting.md` and `Moonlit night crew mistake fixes/group_counting_separation.md`. The following are already covered there and are not repeated: HIT-UAV, BIRDSAI, WiSARD, RGBTDronePerson, NII-CU, VisDrone, UAVDT, KAIST, LLVIP, MONET, TMOT/TP-MOT, LTD, OSU Thermal Pedestrian, BU-TIV, Thermo Presence, GCC, MultiviewX, DroneRGBT, RGBT-CC, MEVA, NAT2021, DarkTrack2021, UAVDark135, MATRIX, the 2025 thermal aerial synthetic pipeline and others. Where an earlier entry gains a new fact (licence or host), it is marked "NEW FACT". Fit codes used throughout:
- (a) a count head or merged-figure splitter for 20-35 px thermal figures;
- (b) a crossing counter at a known gate;
- (c) association or novelty models that use motion only.

Nothing was downloaded. The only link probe was an HTTP HEAD request on one zip, noted below.

## 1. Which datasets exist for line-of-interest, doorway or entrance people counting?

### Takeaway
About a dozen public sets carry crossing or entry/exit labels:
- UCSD, Grand Central and LHI line counts;
- the overhead thermal door set TIDOS;
- the bus-door depth set PCDS;
- the MICC, MIVIA and TVHeads top-view depth sets;
- a road-camera virtual-line set (AVDL).

None is thermal at drone range. The only thermal one (TIDOS, 32x24 px) is non-commercial. The only clearly commercial one (AVDL, CC BY 4.0) is a roadside RGB line-slice set. These sets are mainly useful for borrowing label formats and evaluation protocols, and for offline tests of the crossing logic, not for shipping weights.

### Cited Findings

**Line-of-interest (LOI) counting sets**

- **VISAL "Line Counting Dataset" (Ma & Chan, City University of Hong Kong).**
  - Contents: "ground-truth annotations for line counting on the UCSD, Grand Central, and LHI datasets". Annotations only, in a 7 MB zip.
  - Licence: no licence is stated; users are asked to cite Ma & Chan, CVPR 2013 and IEEE TCSVT 26(10) 2016. Commercial use is unclear.
  - Access: direct link http://visal.cs.cityu.edu.hk/static/downloads/LineCountingDataset.zip. A HEAD request on 2026-12-08 returned 200 OK, 7,133,256 bytes, last modified 2016-02-26.
  - Sources: [VISAL downloads](http://visal.cs.cityu.edu.hk/downloads/)
- **Ma & Chan method (CVPR 2013).** It frames LOI counting as estimating the instantaneous count crossing a line from a temporal slice image, by integer programming. Integrating over an interval gives the cumulative count. Results are reported on UCSD and LHI. — [CVPR 2013 paper](https://openaccess.thecvf.com/content_cvpr_2013/papers/Ma_Crossing_the_Line_2013_CVPR_paper.pdf); [CVF abstract](https://openaccess.thecvf.com/content_cvpr_2013/html/Ma_Crossing_the_Line_2013_CVPR_paper.html)
- **UCSD Pedestrian Dataset (the video under the line counts).**
  - Contents: a stationary camera over a campus walkway. Greyscale, 238x158 px, 10 fps, 2,000 annotated frames, 11-46 people per frame (mean 24.9), 49,885 people in total.
  - Licence: cite-only, no licence stated.
  - Access: direct downloads on VISAL (vidf 787 MB, vidd 672 MB), with people annotations, ROI and counts in a separate 5.3 MB zip.
  - Sources: [ar5iv 1707.07890, dataset table](https://ar5iv.labs.arxiv.org/html/1707.07890); [VISAL downloads](http://visal.cs.cityu.edu.hk/downloads/)
- **Grand Central (train-station trajectories).** OpenTraj lists it as 33:20 min with 12,684 pedestrians. No per-dataset licence is given; the OpenTraj repo itself is MIT. — [OpenTraj](https://github.com/crowdbotp/OpenTraj)
- **LHI video.** No current download location for the LHI source video was found (see Gaps).
- **Zhao, Li, Zhao, Wang, "Crossing-line crowd counting with two-phase deep neural networks" (ECCV 2016).**
  - Contents: a dataset of 5 scenes, 3,100 annotated frames and 5,900 annotated pedestrians. It carries trajectory annotations instead of fixed-line counts, so counts can be derived for any line.
  - Access: no download link was found. The CUHK archive copy of the paper is behind a bot check.
  - Sources: [CUHK archive PDF (search snippet)](https://webarchive.lib.cuhk.edu.hk/20210328155308mp_/http:/www.ee.cuhk.edu.hk/~xgwang/papers/ZhaoLZWeccv16.pdf); [dblp](https://dblp.org/rec/conf/eccv/ZhaoLZW16)
- **AVDL, "Dataset of Annotated Virtual Detection Line for Road Traffic Monitoring" (Namatēvs et al., MDPI Data 7(4):40, 2022).**
  - Contents: one-pixel-wide virtual-line rows stacked over 28-frame fragments (.npy), 74,108 data files plus 74,108 label files. Labels are per-frame integer counts per class crossing the line, not boxes; pedestrian crossings total 9,073.
  - Cameras: 50 fixed cameras about 2.5 m above roads and walkways in Riga; day, night and dusk; 640x480 up to 3072x2048; 15-25 fps.
  - Licence: CC BY 4.0, so commercial use is allowed.
  - Access: Zenodo record 6274296. Data.zip is 2.32 GB and Labels.zip 7.3 MB; the licence was confirmed through the Zenodo API.
  - Sources: [MDPI article](https://www.mdpi.com/2306-5729/7/4/40); [Zenodo](https://zenodo.org/record/6274296)
- **USQ "virtual gate" DNN paper (IEEE TCSVT).** A search snippet says it introduces a 44-hour dataset for counting people who pass a line. The PDF fetch failed (HTTP 405), so the contents and access are unknown. — [USQ repository](https://research.usq.edu.au/download/4cdd0b38d57916d6c69fbdc0f3f8e42afebe4ce7013e44a12e3b2d80ceaf0872/23112476/tcsvt-dnn-virtualgate.pdf)

**Doorway and entrance sets (overhead thermal, depth and RGB-D)**

- **TIDOS (Thermal Images for Door-based Occupancy Sensing, Boston University).**
  - Sensor: a Melexis MLX90640, 32x24 px at 16 fps, about 8 inches above each of 2 doors, looking down.
  - Recordings: 6 recordings with 118,208 frames listed in total and 261 entries/exits (one recording, "High Activity", has 133).
  - Scenarios: several people passing at the same time, lingering in the doorway, a handshake in the doorway, pushing a chair through.
  - Labels: a per-frame room-count vector, one .mat file per sensor per recording. A count changes only when a person has fully left the door frame. Data are JSON files of 16x768 frames per second.
  - Licence: "You may use this dataset for non-commercial purposes", plus a citation of Cokbas, Ishwar, Konrad (CVPRW/PBVS 2020).
  - Access: a form (name, institution, email), "tested only in Chrome"; there is no direct link.
  - Sources: [TIDOS page](https://vip.bu.edu/projects/vsns/cossy/datasets/tidos/); [paper, arXiv 2004.05685](https://arxiv.org/abs/2004.05685v4)
- **The TIDOS method.** One low-resolution thermal sensor sits above each entry/exit, and each event is classified as an entry or an exit from the direction of blob motion. — [CVF paper](https://openaccess.thecvf.com/content_CVPRW_2020/papers/w6/Cokbas_Low-Resolution_Overhead_Thermal_Tripwire_for_Occupancy_Estimation_CVPRW_2020_paper.pdf)
- **PCDS (People Counting DataSet; Sun, Akhtar, Song, Zhang, Li, Mian; IEEE T-ITS 2019).**
  - Sensor: Kinect V1 depth video plus unsynchronised RGB, mounted at the top of bus doors with a pitch angle (not strictly vertical).
  - Scenes: 30 scenes on buses in Xi'an, Xining and Yinchuan, labelled by noise (sunlight) and crowding.
  - Size: the README says 5,464 video pairs (10,908 files); the paper says 4,689 videos. About 9,684 entering and 11,224 exiting passages.
  - Labels: one label.txt per scene with the camera extrinsics, then one line per video giving the entering count, the exiting count and the video type. No boxes or head points.
  - Licence: CC BY-NC-SA 3.0, so no commercial use; for commercial use, contact the authors.
  - Access: Baidu BaiYun with an access code. The Google Drive copy "has been removed for the space limit".
  - Sources: [GitHub](https://github.com/shijieS/people-counting-dataset); [ar5iv 1804.04339](https://ar5iv.arxiv.org/html/1804.04339)
- **MICC People Counting (Bondi, Seidenari, Bagdanov, Del Bimbo; AVSS 2014; University of Florence).**
  - Contents: RGB-D in 3 sequences. FLOW: 1,260 frames, 3,542 heads. QUEUE: 918 frames, 5,031 heads. GROUPS: 1,180 frames, 9,057 heads, people standing in two talking groups.
  - Licence: cite-only.
  - Access: one MICC page reports "Download not found", and the older page URL now returns 404.
  - Sources: [MICC dataset page (search summary)](https://www.micc.unifi.it/vim/datasets/micc-people-counting); [AVSS 2014 paper](https://www.micc.unifi.it/seidenari/publication/avss-14/avss-14.pdf)
- **MIVIA people counting.** RGB and depth from a Kinect mounted overhead at 3.20 m. The DPDnet authors describe it as aimed at people-flow density and reuse it for counting and tracking. The MIVIA page fetched empty, so licence and access were not verified. — [DPDnet, arXiv 2006.01053 (search snippet)](https://arxiv.org/pdf/2006.01053); [MIVIA site](https://mivia.unisa.it/?p=3110)
- **TVHeads (Top-View Heads, VRAI lab, Università Politecnica delle Marche).**
  - Contents: 1,815 top-view depth images (16-bit, 320x240) with 8-bit rescaled copies; head ground truth from six annotators. A retail setting.
  - Licence: "available only for research purposes". A Mendeley Data record exists (DOI 10.17632/nz4hy7yrps.1).
  - Access: a request form; credentials are then sent.
  - Sources: [VRAI page](https://vrai.dii.univpm.it/node/204599); [Mendeley](https://data.mendeley.com/datasets/nz4hy7yrps)
- **Boston University COSSY collection (overhead fisheye).**
  - Sets: HABBOF (4 videos, 5,837 annotated frames, person boxes), CEPDOF, WEPDTOF, MW-R, FRIDA (re-ID) and DEPOF.
  - Terms: downloadable on the condition that "our effort be acknowledged in publications"; commercial terms are not stated.
  - Sources: [COSSY datasets](https://vip.bu.edu/projects/vsns/cossy/datasets); [HABBOF](https://vip.bu.edu/habbof/)
- **Thermal people-counting from fixed cameras (Aalborg University).**
  - Gade, Jørgensen, Moeslund (CVPR 2013), occupancy:
    - Cameras: AXIS Q1922 (8-14 µm), 3 cameras stitched into 1920x480.
    - Size: 37,423 frames, 30 min.
    - Labels: lines of `[timestamp] [number of people inside ROI]`; no boxes or tracks.
    - Access: direct links (a 10 GB ZIP of images plus a ground-truth TXT).
    - Licence: none stated; "Please cite".
  - NEW FACT relative to the earlier note, which had only the format from a search summary. — [AAU thermal datasets page](https://bbh.create.aau.dk/?p=489)
- **Kristoffersen, Dueholm, Gade, Moeslund, "Pedestrian Counting with Occlusion Handling Using Stereo Thermal Cameras" (Sensors 16(1):62, 2016) — data.**
  - Cameras: two synchronised AXIS Q1922-E, 640x480 at 30 fps, 0.7 m baseline, mounted 4 m above ground.
  - Contents: three 5-minute sequences from a public harbour-front event in Aalborg (August 2015).
  - Access: ThermalStereoDataset.zip (videos plus calibration).
  - Annotations and licence: neither is stated on the page.
  - NEW FACT: the earlier notes had only the method. — [AAU page](https://vap.aau.dk/?p=944)

### Inferences
- **For (b), the gate counter.**
  - TIDOS's labelling rule is a direct template for the simulator's crossing ground truth and for scoring per event, not per frame. Under that rule, a count changes only when a figure has fully left the gate region.
  - TIDOS also documents its hard cases: simultaneous passes, lingering at the door, two people meeting in the doorway. These match our side-by-side entries.
  - Its 32x24 view from 20 cm is geometrically nothing like a 35-60 m oblique drone view, and it is non-commercial. Use it only for ideas and offline checks.
- **Testing the crossing logic on real walking.**
  - The UCSD, Grand Central and LHI line-count annotations (7 MB, direct download) plus UCSD's video let us test a "count at a known line" routine on real walking dynamics with known directional counts.
  - UCSD people are tiny greyscale figures in a dense flow (11-46 per frame), far denser than crews of 1-5.
  - Its licence is unclear, so use it for internal evaluation only.
- **AVDL** is the only commercially usable crossing-count set found. Its line-slice representation (one pixel row over time) could pre-train a temporal-slice crossing counter, but the viewpoint (2.5 m roadside RGB) and the content (mostly vehicles) are far from our case. Its fit to (b) is low.
- **PCDS, MICC, MIVIA and TVHeads** are depth or RGB-D close-range sets. They add little beyond showing that per-video in/out labels (PCDS) and a "GROUPS" sequence (MICC) are standard ways to stress a counter.

### Gaps
- **Zhao et al. ECCV 2016:** availability and licence of the 5-scene crossing-line set were not found.
- **USQ 44-hour virtual-gate set:** contents and availability were not verified (fetch blocked).
- **LHI source video:** no current host was found. The Line Counting zip holds annotations only, and whether it includes LHI frames is unverified.
- **MIVIA:** sequence counts, labels and licence were not verified (the site returned an empty page).
- **MICC:** whether the data can still be downloaded is unverified ("Download not found").
- **No public set** was found with thermal imagery of a gate or fence hole seen obliquely from 15-50 m with entry/exit labels.

## 2. Which thermal datasets have small groups of pedestrians close together, with tracking IDs, especially from elevated or aerial views at night?

### Takeaway
No new thermal set combines aerial night views, 1-5-person groups and track IDs. The best new elevated-thermal group material comes from Aalborg University sports and occupancy recordings:
- Thermal soccer: CC BY-SA 4.0, 8 people, annotated for tracking. It is the only commercially usable one.
- PD-T: 9 m light poles, 0-40 players, groups and occlusion; licence unknown.
- the sports-arena head-point set (30,000 frames, per-person head points plus counts).

The OTCBVS sets (OSU Color-Thermal, Terravic Motion IR, the 1-5-actor IR/visible stereo set) are research-only. UNIRI-TID is night-time thermal with CC BY 4.0 but has boxes only.

### Cited Findings
- **Thermal soccer dataset (Gade & Moeslund, IPSJ TCVA 2018; Aalborg University).**
  - Contents: four 30-second sequences of 8 people playing soccer in an indoor arena (40x20 m).
  - Cameras: three AXIS Q1922 thermal cameras (640x480, 25 fps) stitched to 1920x480.
  - Annotations: "manually annotated for tracking".
  - Licence: Kaggle lists CC BY-SA 4.0, so commercial use is allowed with attribution and share-alike.
  - Size: the Kaggle API reports 878,853,368 bytes on the dataset view and 1,725,154,931 bytes in the search listing (inconsistent).
  - Access: a Kaggle account or API token is needed.
  - Sources: [Kaggle API record](https://www.kaggle.com/datasets/aalborguniversity/thermal-soccer-dataset); [AAU VBN record](https://vbn.aau.dk/en/datasets/thermal-soccer-dataset-tracking-sports-players)
- **AAU sports-arena "person annotation" thermal set.**
  - Contents: about 16 min / 30,000 frames.
  - Annotations: per-person head positions in image coordinates per frame, a per-frame person count (the examples show 7-8), court corners and a homography to world coordinates.
  - Access: direct 7z downloads.
  - Licence: none stated.
  - Source: [AAU thermal datasets page](https://bbh.create.aau.dk/?p=489)
- **PD-T, listed on Kaggle as "AAU-PD-T" (Huda, Hansen, Gade, Moeslund, "The Effect of a Diverse Dataset for Transfer Learning in Thermal Person Detection", Sensors 20(7):1982, 2020).**
  - Cameras: Axis Q1921 (384x288) and Q1922 (640x480), about 9 m up on light poles, at 10 outdoor sports fields over 20 weeks (January-April 2018).
  - Size: 1,941 training frames with 5,590 persons, plus 1,000 test frames.
  - Content: 0-40 players per image, "occlusion (people in groups)", far-viewpoint and low-resolution categories, snow, wind and opposite or similar temperature conditions.
  - Annotations: bounding boxes (MATLAB Image Labeler).
  - Licence: the paper gives no licence statement; Kaggle shows "Unknown" (372 MB). The paper points to http://www.vap.aau.dk/dataset/.
  - Sources: [MDPI HTML](https://www.mdpi.com/1424-8220/20/7/1982/htm); [Kaggle API record](https://www.kaggle.com/datasets/noorulhuda90/aaupdt)
- **OTCBVS collection (terms and new sets).** The collection "is to be used for educational and research purposes only", with registration (name, institution, email) for downloads. The site's TLS certificate had expired on 2026-12-08; the page was read over plain HTTP.
  - Dataset 03, OSU Color-Thermal:
    - Cameras: Raytheon PalmIR 250D plus Sony TRV87 on a tripod about 3 storeys up, over busy campus pathway intersections.
    - Size: 6 sequences, 17,089 images at 320x240, about 30 Hz.
    - Extras: homography registration and tracking-result files by Alex Leykin.
  - Dataset 05, Terravic Motion IR: 18 thermal sequences at 320x240, including 11 outdoor motion and tracking scenarios.
  - Dataset 10, Pedestrian Infrared/visible Stereo Video: four pairs at 480x360 "with 1 to 5 actors walking around and occluding each other"; disparity ground truth only.
  - Sources: [OTCBVS benchmark page](http://vcipl-okstate.org/pbvs/bench/); OSU Color-Thermal person annotations appeared only in 2017 — [TIB record](https://service.tib.eu/ldmservice/dataset/bibtex/osu-color-thermal-database)
- **UNIRI-TID (University of Rijeka) — NEW FACTS.** The earlier note had only "answered as live".
  - Content: night-time LWIR video of people walking, running or hunched at various ranges near forest areas, simulating illegal border movement, in clear, fog and rain.
  - Size: 6,111 annotated frames (2,663 clear, 1,135 fog, 2,313 rain) from 23,835 extracted; the abstract says 7,412.
  - Annotations: Human and Dog boxes in YOLO, VOC and COCO formats.
  - Licence: CC BY 4.0.
  - Access: an IEEE login is needed. The page says "Open Access" but also "requires an IEEE DataPort Subscription" (conflict).
  - Viewpoint: camera height not stated.
  - Source: [IEEE DataPort](https://ieee-dataport.org/open-access/thermal-image-dataset-person-detection-uniri-tid)
- **AAU VAP Trimodal People Segmentation (indoor).** 5,724 annotated frames (RGB, thermal, depth), 3 people per scene, each with a unique ID at pixel level. CC BY 4.0 on Kaggle. — [Kaggle API record](https://www.kaggle.com/datasets/aalborguniversity/trimodal-people-segmentation)
- **Edinburgh "Ceilidh" overhead video.**
  - Contents: 16 dances, 640x480 at about 8 fps, up to 10 dancers per frame, close formations.
  - Ground truth: per-dancer position and state per frame, held in a fixed 10-row array. Explicit track IDs are not described.
  - Licence: CC BY-NC-SA.
  - Access: direct download (alldata.tar, about 408 MB).
  - Modality: visible light, not thermal.
  - Source: [Ceilidh page](https://homepages.inf.ed.ac.uk/rbf/CEILIDHDATA)
- **Searches for a 2025-2026 thermal pedestrian MOT set from drones** returned nothing beyond already-catalogued items (VT-MOT, M3OT for vehicles, PTB-TIR, TP-MOT). — [VT-MOT, arXiv 2408.00969](https://arxiv.org/abs/2408.00969v1); [M3OT](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12686387/)

### Inferences
- **Thermal soccer** is the most usable new real thermal source for (a) and (c) that may ship.
  - Eight people move fast and erratically in close contact, seen by elevated thermal cameras with no colour cue.
  - Merged blobs of 2-3 players should be common, so crops with known member counts (from the tracking ground truth) can test or fine-tune a merged-figure count head.
  - Share-alike binds redistributed adaptations of the data. Whether a trained model counts as an adaptation is a legal question; if crops are never redistributed, attribution is the main duty (unverified legal reading).
  - Person size in pixels is not stated. It is likely tens of pixels in 1920x480 stitched frames (unverified).
- **PD-T and the sports-arena head-point set** are the best real elevated-thermal group sets: 9 m poles, groups of players, far and low-resolution categories, head points with counts. Their licences are unknown or not stated, so they are for internal evaluation only unless Aalborg grants permission.
- **UNIRI-TID** is the closest scenario match (night, intruders walking, running or hunched near a forest; CC BY 4.0), but it has single-frame boxes only and the camera height is unknown. It fits detector pre-training better than (a), (b) or (c).
- **OTCBVS sets** are research-only and too small or old (320x240) to matter for shipping.

### Gaps
- Whether the thermal soccer annotations contain persistent IDs per player and boxes, or only positions, was not read from the files.
- The PD-T licence is unknown. Whether the vap.aau.dk/dataset link still serves it was not checked.
- No night thermal set seen from 15-50 m up with 1-5-person groups and IDs was found.

## 3. Which aerial/UAV or overhead person datasets with tiny people in groups and identities are new relative to the earlier notes?

### Takeaway
New entries are mostly trajectory sets, not pixel sets:
- Edinburgh Informatics Forum: overhead from 23 m, 92,000+ tracks, 5 named entrances and exits; licence not stated.
- DUT and CITR: drone top-down trajectories with 4K source videos; no licence.
- uniD: drone, campus shared space with about 8,600 vulnerable road users; non-commercial.
- TU/e Crowdflow: overhead Kinect head tracks; 4TU general terms.
- RealMvMoAT (July 2026): 5 UAV plus 2 ground views, 7.3M identity boxes; licence and modality unknown.

All of these suit (c), motion-only association and novelty, and (b), virtual gates on real tracks, better than (a).

### Cited Findings
- **Edinburgh Informatics Forum Pedestrian Database (Robert Fisher; Majecka 2009 MSc).**
  - Camera: overhead, about 23 m above the floor, 640x480 at 24.7 mm per pixel, about 9 fps.
  - Size: 92,000+ trajectories by July 2010 (about 1,000 per working day, about 132 days).
  - Gates: named entrances and exits (front door, cafe, stairs, elevator/night exit, labs).
  - Files: detections (blob centre, box, 64-bin RGB histogram), tracks and splines as MATLAB structures. Raw images were not kept, apart from tiny samples.
  - Licence: none; "© 2010 Robert Fisher", please cite. Commercial use is not addressed.
  - Access: direct zip links per day.
  - Source: [Forum page](https://homepages.inf.ed.ac.uk/rbf/FORUMTRACKING); [NIST BDBC entry](https://tsapps.nist.gov/BDBC/Search/Details/516)
- **DUT and CITR (Yang, Li, Redmill, Özgüner, arXiv 1902.00487).**
  - Recording: a hovering drone looking down.
  - DUT: 1,793 pedestrian trajectories on a crowded campus (17 crosswalk and 11 shared-space clips). The camera is a DJI Mavic Pro at 23.98 fps; video is 4K and coordinates are in 1920x1080 px with metre ratios.
  - CITR: about 340 trajectories from controlled experiments.
  - Files: filtered CSV files (id, frame, x, y, vx, vy).
  - Access: stabilised raw videos on Google Drive or Baidu (code given).
  - Licence: no LICENSE file in either repo (GitHub API: none).
  - Sources: [DUT repo](https://github.com/dongfang-steven-yang/vci-dataset-dut); [paper](https://arxiv.org/abs/1902.00487v1)
- **uniD (leveLXData, formerly fka; ika, RWTH Aachen).**
  - Contents: drone recordings of a shared space by the campus; about 1,380 vehicles and about 8,600 vulnerable road users, mostly pedestrians; 13 recordings; 25 fps.
  - Licence: non-commercial use only, no redistribution, access by application form. The exact licence wording was read only through a third-party doc page.
  - Source: [tactics2d uniD page](https://tactics2d.readthedocs.io/en/latest/dataset_support/unid/)
- **Crowdflow, diluted pedestrian dynamics in the Metaforum, Eindhoven University of Technology (TU/e) (4TU).**
  - Contents: an overhead Kinect, about 250,000 trajectories collected 2013-2015. The published subset has 20,000 single-walker trajectories (head ID, timestep, raw and smoothed position and velocity).
  - Raw images: none.
  - Licence: "4TU General Terms of Use", so commercial use is unclear.
  - Access: direct data.zip (16 MB, MD5 given).
  - Source: [4TU record](https://data.4tu.nl/datasets/b8e30f8c-3931-4604-842a-77c7fb8ac3fc)
- **RealMvMoAT ("Beyond Appearance…", Wu, Jiao, Han et al., arXiv 2607.23803, submitted 26 July 2026).**
  - Contents: 7 moving cameras (5 UAV, 2 ground), 10 scenes, 504.9K frames, over 7.3M identity-labelled boxes, aimed at cross-view association.
  - Not stated in the abstract: modality, resolution, person size, night content, licence, download link.
  - Source: [arXiv abstract](https://arxiv.org/abs/2607.23803)
- **OpenTraj index.** It collects ETH (750 peds), UCY (786), Grand Central, Edinburgh, Town Centre, ATC (92 days), DUT, CITR, inD, Wildtrack and others. The repo is MIT, but per-dataset licences are not stated. — [OpenTraj](https://github.com/crowdbotp/OpenTraj)
- **UAVDark135 — NEW FACTS.** The dataset is hosted only on Baidu Pan (extraction code on the page), and the ADTrack_v2 repo has no LICENSE file. — [ADTrack_v2](https://github.com/vision4robotics/ADTrack_v2)

### Inferences
- **For (c), motion-only association or novelty.**
  - Edinburgh Forum suits a "same person or new arrival?" model fitted on real walking motion: 92k overhead tracks, a fixed set of doors, groups walking together.
  - Its frame rate (about 9 fps) and overhead geometry are close to a hovering drone looking down.
  - At 24.7 mm per pixel, a 0.45-0.6 m shoulder width spans about 18-24 px (own arithmetic), similar to our 20-35 px figures. Appearance is absent from the released data anyway.
  - Licence unclear: internal testing only.
- **For (b), virtual gates.** A virtual "fence hole" line can be placed across any Forum doorway or any DUT crosswalk. Real tracks then give exact crossing ground truth for checking a counter that sees only noisy detections (inject merges and dropouts to mimic thermal).
- **Crowdflow's 20,000 single walkers** give clean speed and turning statistics for motion priors.
- **None of these sets** are thermal or night. Their value is real human motion statistics, not imagery.

### Gaps
- Still unknown for RealMvMoAT: modality (RGB or thermal), person size, licence, access.
- The uniD licence was read second-hand; the official leveLXData terms were not fetched.
- Whether Forum tracks mark groups or doors per trajectory, beyond the door map, was not checked.

## 4. Are there synthetic thermal human datasets or generators with commercial-use licences?

### Takeaway
No new released synthetic thermal human dataset with a commercial licence was found, beyond BIRDSAI's AirSim-W part (CDLA-Permissive, already catalogued).

Commercially usable generators do exist:
- AirSim's infrared mode (MIT): a lookup from segmentation IDs to digital counts using temperature, emissivity and camera response, not physics-based rendering.
- RGB-to-thermal translation code under MIT: ThermalGen, PID, sRGB-TIR, InfraGAN. DiffV2IR is under Apache-2.0.

For all of these, only the code licence was checked. The terms of the pretrained weights and their training data were not.

### Cited Findings
- **AirSim infrared mode.** `create_ir_segmentation_map.py` "uses temperature, emissivity, and camera response information to estimate the thermal digital count… and then reassigns the segmentation IDs in AirSim to match". Values are shipped for the Africa environment, for animals and plants; people are not mentioned. — [AirSim InfraredCamera docs](https://microsoft.github.io/AirSim/InfraredCamera/)
- **AirSim licence and status.**
  - The licence is MIT ("Copyright (c) Microsoft Corporation"). — [LICENSE](https://raw.githubusercontent.com/microsoft/AirSim/main/LICENSE)
  - On 2026-12-08 the GitHub API reported archived=false with a last push on 2026-09-15.
  - The Colosseum fork (CodexLabsLLC) keeps the MIT licence and is archived=true. — [Colosseum LICENSE](https://raw.githubusercontent.com/CodexLabsLLC/Colosseum/main/LICENSE)
- **BIRDSAI's AirSim settings.** The supplement used 38-39 °C body temperatures and emissivity 0.98 (for a lion). — [BIRDSAI supplement](https://openaccess.thecvf.com/content_WACV_2020/supplemental/Bondi_BIRDSAI_A_Dataset_WACV_2020_supplemental.pdf)
- **Code licences of RGB-to-thermal translators (GitHub API, 2026-12-08):**
  - arplaboratory/ThermalGen (NeurIPS 2025): MIT;
  - fangyuanmao/PID (Physics-Informed Diffusion for infrared): MIT;
  - RPM-Robotics-Lab/sRGB-TIR (edge-guided multi-domain RGB-to-TIR): MIT;
  - makifozkanoglu/InfraGAN: MIT;
  - LidongWang-26/DiffV2IR: Apache-2.0.
  - Sources: [ThermalGen](https://github.com/arplaboratory/ThermalGen); [PID](https://github.com/fangyuanmao/PID); [sRGB-TIR](https://github.com/RPM-Robotics-Lab/sRGB-TIR); [InfraGAN](https://github.com/makifozkanoglu/InfraGAN); [DiffV2IR](https://github.com/LidongWang-26/DiffV2IR)
- **ThermalSynth (WACVW 2023)** uses Unity to place synthetic characters on real thermal backgrounds for fall detection; no licence was found. — [CVF paper](https://openaccess.thecvf.com/content/WACV2023W/RWS/papers/Madan_ThermalSynth_A_Novel_Approach_for_Generating_Synthetic_Thermal_Human_Scenarios_WACVW_2023_paper.pdf)
- **ThermVision-DB (2026)** is synthetic LWIR faces (diffusion), under a non-commercial licence. Not relevant to bodies. — [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12907868/)
- **Caltech Aerial RGB-Thermal (ECCV 2024).**
  - Contents: real, not synthetic; natural terrain; 10 semantic classes; whether people are included was not confirmed.
  - Licence: the repo LICENSE is CC BY-NC-SA 4.0, so no commercial use.
  - Source: [LICENSE](https://raw.githubusercontent.com/aerorobotics/caltech-aerial-rgbt-dataset/main/LICENSE)
- **Kaggle merged thermal sets carrying permissive uploader licences.**
  - "Aerial UAV Thermal – Inferred Unified Dataset": CC0, 13.2 GB, 27,925 images from 6 sources including LLVIP, with YOLO-inferred car pseudo-labels.
  - "thermal_car_person_otherVehicle": MIT, 13.1 GB, 50,374 images, 134,853 person boxes, built from HIT-UAV and others.
  - Sources: [Kaggle record 1](https://www.kaggle.com/datasets/umuttuygurr/aerial-uav-thermal-inferred-unified-dataset); [Kaggle record 2](https://www.kaggle.com/datasets/ugurhandasdemir/thermal-car-person-othervehicle)

### Inferences
- **AirSim's IR mode is not physics-based.** It colours segmentation by a temperature lookup, so in practice it equals our own simulator's thermal rendering. It adds no realism.
- **Translation as a realism layer.** The MIT or Apache translators could turn RGB renders, or permissively licensed RGB aerial footage, into pseudo-thermal. Before shipping anything trained on their outputs, check:
  - the licence of the released weights;
  - the licences of the paired RGB-T sets they were trained on (often non-commercial, such as KAIST).
- **The Kaggle merged sets** relabel source data under CC0 or MIT. An uploader cannot relicense non-commercial sources such as LLVIP. Treat the original source licences as binding (legal inference).

### Gaps
- Weight licences and training-data provenance for ThermalGen, PID, sRGB-TIR, InfraGAN and DiffV2IR were not checked.
- No Unreal- or Unity-based thermal human renderer with a stated commercial licence was found, apart from AirSim's seg-ID mapping.
- Whether CARLA has a usable thermal sensor was not researched.

## 5. Which candidates can be downloaded right now without special access, and which licences allow commercial use? (summary)

### Takeaway
Direct, no-login downloads:
- VISAL Line Counting (7 MB) and UCSD video;
- Edinburgh Forum and Ceilidh;
- TU/e Crowdflow;
- AVDL (Zenodo);
- the AAU Gade counting, sports-arena and stereo-thermal sets;
- DUT and CITR trajectories (raw video on Google Drive or Baidu).

Account or form needed: Kaggle (thermal soccer, PD-T, LINAIGE, Trimodal), IEEE DataPort (UNIRI-TID), TIDOS, OTCBVS, TVHeads, uniD. Baidu-only: PCDS, UAVDark135.

Commercial use is clearly allowed only for AVDL, thermal soccer (share-alike), AAU Trimodal, LINAIGE, UNIRI-TID (with a conflicting note) and the generator code.

### Cited Findings
| Item | Modality / view | Licence (commercial?) | Access | Fit | Source |
|---|---|---|---|---|---|
| VISAL Line Counting (UCSD, Grand Central, LHI line GT) | grey/RGB, elevated fixed | none stated, cite (unclear) | direct zip, 7 MB, live 2026-12-08 | b | [VISAL](http://visal.cs.cityu.edu.hk/downloads/) |
| UCSD Pedestrian (vidf/vidd) | grey 238x158, elevated | cite (unclear) | direct, 787/672 MB | b, c | [VISAL](http://visal.cs.cityu.edu.hk/downloads/) |
| Zhao ECCV 2016 crossing-line set | RGB, 5 scenes | unknown | not found | b | [dblp](https://dblp.org/rec/conf/eccv/ZhaoLZW16) |
| AVDL | RGB line slices, 2.5 m roadside | CC BY 4.0 (yes) | Zenodo direct, 2.3 GB | b (weak) | [Zenodo](https://zenodo.org/record/6274296) |
| TIDOS | thermal 32x24, overhead door | non-commercial (no) | form, Chrome only | b | [TIDOS](https://vip.bu.edu/projects/vsns/cossy/datasets/tidos/) |
| PCDS | depth+RGB, bus door | CC BY-NC-SA 3.0 (no) | Baidu with code; Google Drive removed | b | [GitHub](https://github.com/shijieS/people-counting-dataset) |
| MICC People Counting | RGB-D top view | cite (unclear) | "Download not found" | a, b | [MICC](https://www.micc.unifi.it/vim/datasets/micc-people-counting) |
| TVHeads | depth top view | research only (no) | form, credentials | a | [VRAI](https://vrai.dii.univpm.it/node/204599) |
| COSSY fisheye sets (HABBOF etc.) | RGB overhead fisheye | acknowledge in publications (unclear) | per-set pages | a, c | [COSSY](https://vip.bu.edu/projects/vsns/cossy/datasets) |
| Gade 2013 thermal counting | thermal 1920x480 stitched | none stated (unclear) | direct, 10 GB | a | [AAU](https://bbh.create.aau.dk/?p=489) |
| AAU sports-arena head points | thermal, elevated | none stated (unclear) | direct 7z | a, c | [AAU](https://bbh.create.aau.dk/?p=489) |
| Thermal soccer | thermal 1920x480, elevated | CC BY-SA 4.0 (yes, share-alike) | Kaggle login | a, c | [Kaggle](https://www.kaggle.com/datasets/aalborguniversity/thermal-soccer-dataset) |
| PD-T ("AAU-PD-T") | thermal, 9 m poles | Unknown | Kaggle login / vap.aau.dk | a | [MDPI](https://www.mdpi.com/1424-8220/20/7/1982/htm) |
| AAU stereo thermal (Kristoffersen) | thermal stereo, 4 m | none stated (unclear) | direct zip | a | [AAU](https://vap.aau.dk/?p=944) |
| AAU VAP Trimodal | RGB/thermal/depth, indoor | CC BY 4.0 (yes) | Kaggle login | a (weak) | [Kaggle](https://www.kaggle.com/datasets/aalborguniversity/trimodal-people-segmentation) |
| LINAIGE (NEW FACT: licence) | 8x8 IR array, ceiling | CC BY 4.0 on Kaggle (yes) | Kaggle login | a (weak) | [Kaggle](https://www.kaggle.com/datasets/francescodaghero/linaige) |
| UNIRI-TID | thermal, night, ground | CC BY 4.0 (yes; page also says subscription) | IEEE login | detector | [DataPort](https://ieee-dataport.org/open-access/thermal-image-dataset-person-detection-uniri-tid) |
| OTCBVS (OSU Color-Thermal, Terravic Motion IR, Dataset 10) | thermal (+RGB), elevated/close | education and research only (no) | registration | a | [OTCBVS](http://vcipl-okstate.org/pbvs/bench/) |
| Edinburgh Informatics Forum | overhead 23 m, tracks only | © R. Fisher, cite (unclear) | direct per-day zips | b, c | [Forum](https://homepages.inf.ed.ac.uk/rbf/FORUMTRACKING) |
| Edinburgh Ceilidh | RGB overhead, up to 10 people | CC BY-NC-SA (no) | direct, 408 MB | a, c | [Ceilidh](https://homepages.inf.ed.ac.uk/rbf/CEILIDHDATA) |
| TU/e Crowdflow | overhead Kinect head tracks | 4TU General Terms (unclear) | direct, 16 MB | c | [4TU](https://data.4tu.nl/datasets/b8e30f8c-3931-4604-842a-77c7fb8ac3fc) |
| DUT / CITR | drone top-down, 4K | no licence (unclear) | GitHub CSV; video on Google Drive/Baidu | b, c | [DUT](https://github.com/dongfang-steven-yang/vci-dataset-dut) |
| uniD | drone top-down | non-commercial (no) | application form | c | [tactics2d](https://tactics2d.readthedocs.io/en/latest/dataset_support/unid/) |
| RealMvMoAT | 5 UAV + 2 ground views | unknown | no link | c | [arXiv](https://arxiv.org/abs/2607.23803) |
| AirSim IR mode | synthetic seg-to-IR | MIT (yes) | GitHub | generator | [LICENSE](https://raw.githubusercontent.com/microsoft/AirSim/main/LICENSE) |
| ThermalGen / PID / sRGB-TIR / InfraGAN | RGB-to-TIR translation code | MIT (code) | GitHub | realism layer | [ThermalGen](https://github.com/arplaboratory/ThermalGen) |
| DiffV2IR | RGB-to-IR diffusion code | Apache-2.0 (code) | GitHub | realism layer | [DiffV2IR](https://github.com/LidongWang-26/DiffV2IR) |

### Inferences
- **Material that could feed something shipped:**
  - thermal soccer (merged-count crops; CC BY-SA 4.0);
  - AVDL (line-slice crossing counts; CC BY 4.0);
  - UNIRI-TID (night thermal detector data; CC BY 4.0, if the subscription note is wrong);
  - AAU Trimodal and LINAIGE (marginal);
  - the MIT or Apache generator code.
- **Most useful for internal evaluation only (unclear or non-commercial):**
  - Edinburgh Forum, a fixed-door overhead track set, for (b) and (c);
  - the VISAL line counts, for (b);
  - PD-T and the AAU arena head points, for (a);
  - TIDOS, for gate-event labelling ideas.
- **Our own simulator logs remain the only source** that matches the geometry (35-60 m oblique thermal, a fence hole, 1-5-man crews).

### Gaps
- Whether each "direct" link still serves data was checked only for the VISAL Line Counting zip (HEAD 200). The other direct links were read from their pages, not probed.
- Not checked: the Kaggle download sizes (one record gives two different sizes), whether the vap.aau.dk/dataset/ link for PD-T is live, and the official uniD licence text.

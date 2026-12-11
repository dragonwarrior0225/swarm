# Public datasets for detecting people from drones/UAVs in thermal infrared and visible imagery (catalog, status December 2026)

Conventions: "live" means the URL answered HTTP 200/206 from the research machine on 2026-12-07; "link not verified" means the official link could not be reached or confirmed on that date. Publisher, DOI and Zenodo pages that refuse automated requests (HTTP 403/202) were checked by DOI resolution or by an earlier page fetch instead; all 42 arXiv ids were matched to their titles through the arXiv API. Relevance is judged against a patrol drone at 15-22 m looking 20-50 degrees down, people 10-60 px tall, with a 640x512 8-bit white-hot thermal camera, a 640x480 wide RGB camera and a zoom lens that is a monochrome near-infrared-illuminated view at night. The web-search budget of the session ran out before a last sweep for 2025-2026 releases; what that leaves open is listed under Gaps.

## 1. Thermal-from-drone person datasets (HIT-UAV, BIRDSAI, NII-CU, WiSARD, "POP"-style sets, DroneVehicle, anti-poaching sets, 2023-2026 releases); which have people as small as 10-30 px?

### Takeaway

NII-CU is the only public set whose sensor and geometry match the patrol case (FLIR Vue Pro 640 in White Hot, 640x512, 20-50 m, cameras 45 degrees down), and label files read in this session show that WiSARD thermal (median person height 27 px at 640x512), BIRDSAI (median 28 px) and HIT-UAV (median 19 px, 93% of persons at 10-30 px) already sit inside the 10-60 px band. RGBTDronePerson and RGBT-Tiny cover the under-20 px end, MONET would add permissively licensed volume but its download links currently lead to a sign-in page, no dataset named "POP" could be identified, and DroneVehicle contains no persons.

### Cited Findings

**HIT-UAV (high altitude, thermal only)**
- 2,898 thermal images sampled from 43,470 video frames; DJI Matrice M210 V2 with a Zenmuse XT2 (FLIR long-wave camera, 640x512, 25 mm lens); flight altitude 60-130 m, camera angle 30-90 degrees, day and night; schools, parking lots, roads, playgrounds — [arXiv 2204.03245](https://arxiv.org/abs/2204.03245)
- Instances: Person 12,312, Car 7,311, Bicycle 4,980, OtherVehicle 148, DontCare 148; split 2,029 train / 290 val / 579 test; horizontal and oriented boxes in VOC XML and COCO JSON; file names encode day/night, altitude and camera angle — [arXiv 2204.03245](https://arxiv.org/abs/2204.03245); [GitHub README](https://github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset)
- File names follow T_HH(H)_AA_W_NNNNN, where T is the shooting time (0 day, 1 night), HH(H) the altitude and AA the camera angle; the paper gives person size only as a figure — [arXiv 2204.03245](https://arxiv.org/abs/2204.03245)
- Measured in this session from the three COCO-style label files in the repository (normal_json/annotations/train.json, val.json, test.json): 2,898 images, all 640x512; 12,312 Person boxes with height percentiles 5/25/50/75/95 = 12/16/19/23/30 px (median width 12 px); 93% of Person boxes are 10-30 px high, 6% are 30-60 px and under 1% are below 10 px; median height falls from 21 px at 60 m to 14-15 px at 120-130 m; half of the Person boxes (6,268) are at 60 m and 78% (9,573) are in night images — [GitHub](https://github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset)
- Download: Zenodo record 7633134, version 1.2.1 (2023-02-12), one zip of 814.8 MB, licence CC0 1.0, DOI 10.5281/zenodo.7633134, no registration — [Zenodo](https://zenodo.org/records/7633134); the GitHub repository also carries the data folders (normal_json, normal_xml, rotate_json, rotate_xml, yolo_labels), but its licence file is CC BY 4.0, which differs from the CC0 on Zenodo — [GitHub](https://github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset). A Kaggle mirror is live (its licence field was not read) — [Kaggle mirror](https://www.kaggle.com/datasets/pandrii000/hituav-a-highaltitude-infrared-thermal-dataset)
- Paper: Suo, Wang, Zhang, Chen, Zhou, Shi, "HIT-UAV: A high-altitude infrared thermal dataset for Unmanned Aerial Vehicle-based object detection", Scientific Data 10, 227 (2023), arXiv 2204.03245 — [Scientific Data](https://doi.org/10.1038/s41597-023-02066-6)

**BIRDSAI (anti-poaching, night, real + synthetic thermal)**
- 48 real thermal videos (about 62k frames) of humans and animals at night in Southern Africa from anti-poaching flights, plus 124 synthetic videos (about 100k frames) rendered with AirSim-W; fixed-wing UAV at roughly 60-120 m flying 12-16 m/s; FLIR Vue Pro 640 (also Tamarisk 640), typical frame 640x480, 8-bit — [WACV 2020 paper](https://openaccess.thecvf.com/content_WACV_2020/papers/Bondi_BIRDSAI_A_Dataset_for_Detection_and_Tracking_in_Aerial_Thermal_WACV_2020_paper.pdf)
- Annotation: MOT-style CSV per video with frame number, object id, x, y, w, h, class (0 animal, 1 human), species, occlusion flag and noise flag, so boxes carry track ids — [LILA page](https://lila.science/datasets/conservationdrones); [helper code](https://github.com/exb7900/BIRDSAI)
- Object size: videos are tagged "small" when the average box area is below 200 px^2 (the median over the real data) and "large" above 2,000 px^2 — [WACV 2020 paper](https://openaccess.thecvf.com/content_WACV_2020/papers/Bondi_BIRDSAI_A_Dataset_for_Detection_and_Tracking_in_Aerial_Thermal_WACV_2020_paper.pdf)
- Measured in this session from the annotation CSVs inside the two real zips (read through HTTP range requests): 48 annotated videos, 61,994 frames, 34,645 human boxes and 131,576 animal boxes; human box height percentiles 5/25/50/75/95 = 9/18/28/35/46 px (median width 17 px); 7% of human boxes are under 10 px high, 52% are 10-30 px, 40% are 30-60 px and under 1% are larger; 6.7% of human boxes carry the occlusion flag; six sampled frames measured 640x512, 700x321, 637x418 and 635x329, so frame size varies between videos — [real train zip](https://storage.googleapis.com/public-datasets-lila/conservationdrones/v01/conservation_drones_train_real.zip); [real test zip](https://storage.googleapis.com/public-datasets-lila/conservationdrones/v01/conservation_drones_test_real.zip)
- A later paper counts the real part as 62K frames with 154K boxes, which is lower than the 166K boxes found in the CSVs — [arXiv 2304.05417](https://arxiv.org/abs/2304.05417)
- Download: three zips served from Google Cloud through LILA, no registration: real train 2.1 GB, real test 1.6 GB, simulated train 39.5 GB; licence CDLA-Permissive 1.0 — [LILA page](https://lila.science/datasets/conservationdrones); direct file (live): [conservation_drones_train_real.zip](https://storage.googleapis.com/public-datasets-lila/conservationdrones/v01/conservation_drones_train_real.zip)
- Paper: Bondi, Jain, Aggrawal, Anand, Hannaford, Kapoor, Piavis, Shah, Joppa, Dilkina, Tambe, "BIRDSAI: A Dataset for Detection and Tracking in Aerial Thermal Infrared Videos", WACV 2020 (no arXiv id found) — [project page](https://sites.google.com/view/elizabethbondi/dataset)

**NII-CU MAPD (multispectral aerial person detection; closest match)**
- 5,880 aligned RGB + far-infrared pairs of people taken from a drone flying at 20-50 m with the cameras pointed 45 degrees down; one site (baseball field and surroundings, Chiba, Japan, January 2020); RGB from a Zenmuse X3 (3840x2160), thermal from a FLIR Vue Pro 640 in White Hot palette (640x512 before alignment) — [project page](https://www.nii-cu-multispectral.org/)
- 16.7k person labels in 5.0k training images and 2.0k in 0.9k test images (5.9k frames in total) — [project page](https://www.nii-cu-multispectral.org/)
- Labels: one tab-delimited CSV per image pair, `x1 y1 x2 y2 type occluded bad` in RGB pixel coordinates; type 0 = visible in both, 1 = thermal only, 2 = RGB only; occluded 0/1 (partially occluded); bad 0/1 (motion-blurred) — [project page](https://www.nii-cu-multispectral.org/)
- Download: one Dropbox folder holding NII_CU_MAPD_dataset.zip (9.1 GB, images + labels) and the unlabelled raw videos (15.2 GB), no registration (the folder page opened without a login wall on 2026-12-07); licence CC BY-NC-SA 3.0, commercial use only by contacting the authors — [project page](https://www.nii-cu-multispectral.org/); [Dropbox folder](https://www.dropbox.com/scl/fo/g1unaotzqxs71o978236n/ADoTYur1wKZRvaiwLAw48II?rlkey=bw9zyqlvlco73a8cmoxaoimck&dl=0)
- Paper: Speth, Goncalves, Rigault, Suzuki, Bouazizi, Matsuo, Prendinger, "Deep Learning with RGB and Thermal Images onboard a Drone for Monitoring Operations", Journal of Field Robotics, 2022 — [doi 10.1002/rob.22082](https://doi.org/10.1002/rob.22082)

**WiSARD (wilderness search and rescue, visual + thermal)**
- Dataset page: 26,862 visual images, 29,989 thermal images, 15,453 synchronized pairs — [WiSARD page](https://sites.google.com/uw.edu/wisard/); contradicted by the paper, which gives 33,786 visual + 22,156 thermal = 55,942 images from 12 locations — [arXiv 2309.04453](https://arxiv.org/abs/2309.04453); a third count (44,588 images, 74,204 annotations) appears in a later comparison table — [arXiv 2603.02541](https://arxiv.org/abs/2603.02541)
- Washington State wilderness in snow, fog, forest and mountains, at dawn, dusk and night; platforms include DJI Mavic 2 Enterprise Advanced (3840x2160 visual + 640x512 thermal), Matrice 600 Pro with FLIR Duo Pro R (640x512 thermal), Inspire 1, Mavic Mini and Phantom 4 Pro; altitude 20-120 m — [arXiv 2309.04453](https://arxiv.org/abs/2309.04453); [WiSARD page](https://sites.google.com/uw.edu/wisard/)
- Labels: YOLO txt next to each image, single class "human"; the paper only says subjects are small in the image and gives no pixel statistics — [arXiv 2309.04453](https://arxiv.org/abs/2309.04453)
- Measured in this session from the archive's file index and a sample of its labels (read through HTTP range requests): WiSARDv1.zip is 43,526,830,098 bytes with 80 flight folders; 29,878 thermal and 26,252 visual images, of which 24,123 thermal and 20,541 visual images have a label file; every labelled thermal folder is 640x512; in a sample of 706 thermal label files (up to 20 per folder, 41 folders) 290 were empty (no person in frame) and the other 416 held 789 boxes, all class 0; person box height percentiles 5/25/50/75/95 = 11/19/27/43/74 px (median width 20 px); 3% of boxes are under 10 px high, 50% are 10-30 px, 38% are 30-60 px and 9.5% are larger — [WiSARDv1.zip](https://drive.google.com/file/d/1PKjGCqUszHH1nMbXUBTwPSDqRabAt_ht/view?usp=sharing)
- Download: WiSARDv1, 40.54 GB, public Google Drive file (it answered anonymous range requests on 2026-12-07), MIT-style licence; a 971.6 MB sample is also offered — [WiSARD page](https://sites.google.com/uw.edu/wisard/); [full set](https://drive.google.com/file/d/1PKjGCqUszHH1nMbXUBTwPSDqRabAt_ht/view?usp=sharing); [sample](https://drive.google.com/file/d/1uSgMXuZGVCrWM_151UcykyHejxxaVHOo/view?usp=sharing)
- Paper: Broyles, Hayner, Leung, "WiSARD: A Labeled Visual and Thermal Image Dataset for Wilderness Search and Rescue", IROS 2022, pp. 9467-9474 — [arXiv 2309.04453](https://arxiv.org/abs/2309.04453)

**MONET (rural, thermal, tracking identities)**
- About 53K thermal images with 162K manually drawn boxes, classes person and vehicle (plus ignore regions), with identities across frames; Workswell WIRIS Security long-wave camera (800x600); rural runway and dirt-road scenarios; altitude 20-130 m; per-frame metadata (attitude, GPS, altitude, speed); annotators flagged occluded targets; on average 2.96 persons per frame — [arXiv 2304.05417](https://arxiv.org/abs/2304.05417)
- Download: three SharePoint folders linked from the repository; on 2026-12-07 all three links redirected to a Microsoft sign-in page, so anonymous access is not verified ([train](https://fbk-my.sharepoint.com/:f:/g/personal/poiesi_fbk_eu/Ep7luptKPA1Po6cp4EKLrm4BsgbZGrZjDnynPwvrv3NGOA?e=bcPyYu), [val](https://fbk-my.sharepoint.com/:f:/g/personal/poiesi_fbk_eu/EllAoY1Kp0dGrJMaPEp9sQwBMlf7VUJ3eOooQ_u5W3b4QQ), [test](https://fbk-my.sharepoint.com/:f:/g/personal/poiesi_fbk_eu/EpDYrUNh-QJEpFWU7GE_BGYBDixyG85Q3Fj4AKlwtZHCIw)); COCO-format labels; repository licence file is CC BY 4.0 — [GitHub](https://github.com/fabiopoiesi/monet_dataset)
- Paper: Riz, Caraffa, Bortolon, Mekhalfi, Boscaini, Moura, Antunes, Dias, Silva, Leonidou, Constantinides, Keleshis, Abate, Poiesi, "The MONET dataset: Multimodal drone thermal dataset recorded in rural scenarios", CVPR Workshops 2023 — [arXiv 2304.05417](https://arxiv.org/abs/2304.05417)

**RGBTDronePerson and VTUAV-det (tiny persons, RGB-T pairs)**
- RGBTDronePerson: 6,125 RGB-T image pairs with 70,880 instances in classes person, rider and crowd (train: 43,006 / 4,869 / 7,316); most objects are smaller than 20 px; licence CC BY 4.0 — [project page](https://nnnnerd.github.io/RGBTDronePerson/)
- Download without registration: [Google Drive folder](https://drive.google.com/drive/folders/1Mi3NXQ-YG1iiIWkPbe3GQoDK68dARMN6?usp=sharing) or [Baidu](https://pan.baidu.com/s/10o8WMPPR7MxhpfgXBMNPQQ?pwd=rr7o); training code at [GitHub](https://github.com/NNNNerd/mmdet-rgbtdroneperson) — [project page](https://nnnnerd.github.io/RGBTDronePerson/)
- The Drive folder lists RGBTDronePerson.zip plus separate COCO-style label files (train_thermal.json, val_thermal.json, sub_train_thermal.json, sub_train_visible.json); the VTUAV-det folder lists VTUAV_v1.0.zip, train_ir.json, val_ir.json and a list of the original sequences — [RGBTDronePerson folder](https://drive.google.com/drive/folders/1Mi3NXQ-YG1iiIWkPbe3GQoDK68dARMN6?usp=sharing); [VTUAV-det folder](https://drive.google.com/drive/folders/1kBomGd7bu-9MiUDGmViHqmV9baN739iG?usp=sharing)
- The same page offers VTUAV-det, a detection conversion of the VTUAV tracking set (11,392 train + 5,378 test pairs, copyright Dalian University of Technology) — [project page](https://nnnnerd.github.io/RGBTDronePerson/); [VTUAV-det folder](https://drive.google.com/drive/folders/1kBomGd7bu-9MiUDGmViHqmV9baN739iG?usp=sharing)
- Paper: Zhang, Xu, Yang, He, Yu, Yu, Xia, "Drone-based RGBT tiny person detection", ISPRS Journal of Photogrammetry and Remote Sensing 204 (2023) 61-76 — [doi 10.1016/j.isprsjprs.2023.08.016](https://doi.org/10.1016/j.isprsjprs.2023.08.016)

**VTUAV (low-altitude RGB-T tracking)**
- 500 sequences with about 1.7 million RGB-T frame pairs; DJI Matrice 300 RTK with Zenmuse H20T; flight height controlled between 5 and 20 m; thermal captured at 640x480 and rescaled for registration; 5 super-classes (pedestrian, vehicle, animal, train, ship) and 13 sub-classes; single-object tracking boxes plus 100 sequences with masks — [arXiv 2204.04120](https://arxiv.org/abs/2204.04120)
- Download via Google Drive from the project page; licence CC BY-NC 4.0 — [project page](https://zhang-pengyu.github.io/DUT-VTUAV/); [Drive folder](https://drive.google.com/drive/folders/1GwYNPcrkUM-gVDAObxNqERi_2Db7okjP?usp=sharing)
- Paper: Zhang, Zhao, Wang, Lu, Ruan, "Visible-Thermal UAV Tracking: A Large-Scale Benchmark and New Baseline", CVPR 2022 — [arXiv 2204.04120](https://arxiv.org/abs/2204.04120)

**RGBT-Tiny (tiny objects, paired video with track ids)**
- 115 paired sequences, 93K frames, 1.2M annotations with tracking ids; 7 categories (ship, car, cyclist, pedestrian, bus, drone, plane); over 81% of objects are smaller than 16x16 px; DJI Mavic 2 at 60-100 m; thermal 640x512 and RGB aligned to it — [arXiv 2406.14482](https://arxiv.org/abs/2406.14482); [GitHub](https://github.com/XinyiYing/RGBT-Tiny)
- Access: by request form linked from the repository ([Google form](https://forms.gle/EeRooNEYzXXporQt9)); no licence is stated; MOT-format labels are published with a follow-up tracker — [GitHub](https://github.com/XinyiYing/RGBT-Tiny); [HGTMT](https://github.com/xuqingyu26/HGTMT)
- Paper: Ying, Xiao, An, Li, He, Li, Cao, Li, Wang, Hu, Xu, Lin, Li, Zhou, Sheng, Liu, "Visible-Thermal Tiny Object Detection: A Benchmark Dataset and Baselines", IEEE TPAMI 2025 — [arXiv 2406.14482](https://arxiv.org/abs/2406.14482)

**VT-MOT (visible-thermal multi-object tracking, partly from drones)**
- 582 video sequence pairs with 401k frame pairs captured from surveillance, drone and handheld platforms; 3.99 million boxes with heavy-occlusion and re-acquisition labels; modalities aligned frame by frame — [GitHub README](https://github.com/wqw123wqw/PFTrack)
- Download: public [Google Drive folder](https://drive.google.com/drive/folders/1YTcfvE1-6imTelXzra9JU-s88Yhe9We_?usp=sharing) holding 25 files of multi-part zip archives (test.zip with test.z01-z04, and the train parts); the README states no licence — [GitHub README](https://github.com/wqw123wqw/PFTrack)
- Paper: "Visible-Thermal Multiple Object Tracking: Large-scale Video Dataset and Progressive Fusion Approach" — [arXiv 2408.00969](https://arxiv.org/abs/2408.00969)

**IndraEye (EO + thermal, slant angles, India)**
- 5,612 images with 145,666 instances in 13 classes including person; EO 1280x720 and thermal 640x480; seven backgrounds, day and night, several altitudes and slant angles; labels in VOC, COCO, YOLO and DOTA formats plus masks — [arXiv 2410.20953](https://arxiv.org/abs/2410.20953); [GitHub](https://github.com/airl-iisc/IndraEye)
- Download through a short link ([bit.ly/indraeye](https://bit.ly/indraeye)) that resolves to a public [Google Drive folder](https://drive.google.com/drive/folders/1J4Y9Tbpz5Kk_VcWO8xh4-6XdrpTkdIYU?usp=sharing); the README states CC BY 4.0 — [GitHub](https://github.com/airl-iisc/IndraEye); [project site](https://sites.google.com/view/indraeye)
- Papers: Manjunath D, Gurunath, Udupa, Gandhamal, Madhu, Sikdar, Sundaram — [arXiv 2410.20953](https://arxiv.org/abs/2410.20953); follow-up at CVPR Workshops 2025 — [arXiv 2504.15728](https://arxiv.org/abs/2504.15728)

**WIT-UAS (wildland fire crews, same sensor format as the patrol camera)**
- Long-wave thermal images of fire crews and vehicles over prescribed burns; FLIR Boson 640x512 pitched 30 or 90 degrees down plus a Seek 320x240 camera; 6,951 images of which 2,062 were manually labelled for humans and vehicles; ROS bags with sensor pitch and altitude are included — [arXiv 2312.09159](https://arxiv.org/abs/2312.09159)
- Download through a script in the repository; no licence is stated there — [GitHub](https://github.com/castacks/WIT-UAS-Dataset)
- Paper: Jong, Yu, Dhrafani, Kailas, Moon, Sycara, Scherer, "WIT-UAS: A Wildland-fire Infrared Thermal Dataset to Detect Crew Assets From Aerial Views", IROS 2023 — [arXiv 2312.09159](https://arxiv.org/abs/2312.09159)

**Other drone-borne thermal or RGB-T sets**
- DroneVehicle: 28,439 RGB-infrared pairs with oriented boxes for five vehicle classes only (no persons), day to night, images 840x712 including a 100 px border around 640x512 content; Baidu-only download — [GitHub](https://github.com/VisDrone/DroneVehicle); [arXiv 2003.02437](https://arxiv.org/abs/2003.02437)
- DroneRGBT: 3,600 RGB-T pairs for crowd counting with head points rather than boxes; direct zip of 0.86 GB (live) — [GitHub](https://github.com/VisDrone/DroneRGBT); [DroneRGBT.zip](https://github.com/VisDrone/DroneRGBT/releases/download/v1.0/DroneRGBT.zip)
- DVTOD: 2,179 misaligned visible-thermal pairs from a DJI Mavic 2 Enterprise Advanced (thermal 640x512, visible 1920x1080) in rain, snow, fog and darkness; Baidu-only download — [GitHub](https://github.com/VDT-2048/DVTOD); [Baidu](https://pan.baidu.com/s/1KMHdbwQwwY0dkEy6TkJC6A?pwd=wqnq); [IEEE TIV 2024](https://ieeexplore.ieee.org/document/10522939)
- VTSaR: visible + infrared search-and-rescue person sets (UA-VTSaR, A-VTSaR, AS-VTSaR) with 19,956 real and 54,749 synthetic (composited) instances; Baidu-only download — [GitHub](https://github.com/zxq309/VTSaR); [news release](https://www.eurekalert.org/news-releases/1081124)
- Caltech Aerial RGB-Thermal: semantic segmentation (person is one class) over natural terrain, FLIR ADK 640x512, aerial trajectories mostly at 40 m, 4,195 annotated thermal images; "non-commercial use only" under CC BY-SA 4.0 — [arXiv 2403.08997](https://arxiv.org/abs/2403.08997); [GitHub](https://github.com/aerorobotics/caltech-aerial-rgbt-dataset); [data record](https://data.caltech.edu/records/cks6g-ps927)
- ForestPersonsIR: 64,142 thermal images with 79,990 person boxes (FLIR Boson class cameras), 579 MB, the thermal counterpart of ForestPersons (people under forest canopy seen from near ground level, as a low-flying drone would), not paired with RGB; gated (automatic) with an ethical-use agreement, CC BY-NC-SA 4.0 — [Hugging Face](https://huggingface.co/datasets/etri/ForestPersonsIR); [arXiv 2603.02541](https://arxiv.org/abs/2603.02541)
- ARH mountain collection (Ulmamei, D'Adamo, Vasile, Hobincu): a DJI M3T mountain search-and-rescue set merged with BIRDSAI, RGBTDronePerson, VTUAV-det, FLIR ADAS v2, HIT-UAV, ASL-TID, OTCBVS, LLVIP and forest thermal images into more than 75,000 single-class YOLO images (30% backgrounds); access by request form — [J. Imaging 2025](https://doi.org/10.3390/jimaging11120436); [request page](https://arh.dcae.pub.ro/projects/people-detection-systems-for-uav/thermal-aerial-images-database-for-people-detection/)
- LSOTB-TIR: 1,400 thermal sequences, over 600K frames and 730K boxes for single-object tracking; data are outside the code's MIT licence and commercial use requires contacting the authors — [GitHub](https://github.com/QiaoLiuHit/LSOTB-TIR); [arXiv 2008.00836](https://arxiv.org/abs/2008.00836)

**"POP" and "thermal person detection from UAV" style sets**
- ASL-TID is the classic set of this kind: Portmann, Lynen, Chli, Siegwart, "People Detection and Tracking from Aerial Thermal Views", ICRA 2014 — [paper](https://core.ac.uk/download/28978797.pdf); a 2025 paper counts about 4,381 annotated images and 2,418 backgrounds in it — [PMC12733663](https://pmc.ncbi.nlm.nih.gov/articles/PMC12733663/); the current ETH dataset index no longer lists it — [ASL datasets](https://projects.asl.ethz.ch/datasets/)
- "People Thermal Images" database: 10,000 thermal crops of 150x150 px (3,000 complete persons, 2,000 partially occluded, 5,000 negatives) cut from quadcopter frames over forest; these are classification crops, not boxes; Ramirez-Ayala, Gonzalez-Hernandez, Salazar, Flores, Lozano — [Sensors 2023, 23(22), 9216](https://doi.org/10.3390/s23229216); the data record is titled "Data set of thermal images of people in forested areas" — [figshare DOI](https://doi.org/10.6084/m9.figshare.24473002.v1)
- JKU Airborne Optical Sectioning: RGB + thermal integral images for finding people under forest canopy, 18 flights over 6 sites, labels included, 5.0 GB, CC BY 4.0 — [Zenodo](https://zenodo.org/records/6382373); [code](https://github.com/JKU-ICG/AOS); paper Schedl, Kurmi, Bimber, Nature Machine Intelligence 2020 — [arXiv 2009.08835](https://arxiv.org/abs/2009.08835)

### Inferences

- Ranking by fit to a 15-22 m, 20-50 degree, 640x512 white-hot camera: NII-CU (same camera family and palette, 45 degrees, 20-50 m) first; WiSARD and BIRDSAI next because their measured person heights (medians 27 and 28 px, about 90% of boxes between 10 and 60 px) match the patrol's person scale even though they fly higher; VTUAV-det (5-20 m) and WIT-UAS (Boson 640x512 pitched 30 degrees) for geometry or sensor; MONET for volume at 20-130 m; HIT-UAV, RGBTDronePerson and RGBT-Tiny for the small end of the size range.
- Answer to "which have people as small as 10-30 px": measured, HIT-UAV (93% of person boxes), BIRDSAI (52%) and WiSARD thermal (50%); stated by the authors, RGBTDronePerson (most under 20 px) and RGBT-Tiny (over 81% under 16x16 px, all classes); estimated, MONET.
- About 41% of sampled WiSARD thermal label files are empty, so the set also supplies a large stock of person-free thermal frames for false-alarm control.
- HIT-UAV is narrower in scale than the other measured sets (almost all persons 12-30 px high) and is dominated by night frames at 60 m, so it suits the far end of the patrol's range; the nearer, larger persons (30-60 px) have to come from WiSARD, BIRDSAI or NII-CU.
- The BIRDSAI "small video" threshold of 200 px^2 (about 14x14 px) describes whole videos and mixes animals with humans; the per-box measurement above is the better guide and puts 92% of human boxes between 10 and 60 px.
- MONET boxes appear to span roughly 10-40 px in width and height, read off the axis ticks of the paper's box-statistics figure rather than from a stated number.
- The two example label rows on the NII-CU page are boxes of 141x260 and 299x474 px in the 3840x2160 RGB frame (12% and 22% of the frame height), so NII-CU also contains persons larger than the target range; its size distribution is not published.
- Sets with other frame sizes (BIRDSAI's mixed 635-700 px wide frames, MONET at 800x600, IndraEye at 640x480) need only padding or a mild resize to fit a 640x512 input, so sensor format is not a barrier to mixing them.

### Gaps

- No dataset called "POP" was found in two searches; the three items above are the nearest matches.
- ASL-TID: download link not verified (the old page says it moved; the new index does not list it).
- Person-size distributions are not published for NII-CU, MONET, IndraEye or WIT-UAS, and could not be measured here (Dropbox and SharePoint folders do not allow partial reads); the figures in Inferences for those sets are estimates. The WiSARD figures come from a 706-file sample, not the full label set.
- On 2026-12-07 anonymous Google Drive downloads of the RGBTDronePerson and VTUAV-det annotation files returned Google's "Quota exceeded, too many users have viewed or downloaded this file recently" page, so their box sizes could not be measured; the same happened for VisDrone and NOMAD files but not for WiSARD, so the limit is probably tied to anonymous access from the requesting network rather than to these datasets, but that was not established.
- MONET: anonymous access not verified, because the three SharePoint links redirected to a Microsoft sign-in page on 2026-12-07; whether any Microsoft account is enough, or the shares have lapsed, was not tested.
- Not verified: NII-CU and MONET day/night coverage; flight altitude of RGBTDronePerson; classes and person counts of DVTOD; image counts of VTSaR; licence of WIT-UAS, RGBT-Tiny, VT-MOT, DVTOD, VTSaR, DroneRGBT and DroneVehicle (none stated); download size of MONET, RGBTDronePerson, VT-MOT and IndraEye; licence of the "People Thermal Images" figshare record (page blocked).
- The share of VT-MOT sequences shot from drones and its class list were not read.
- UNIRI-TID ([IEEE DataPort page](https://ieee-dataport.org/open-access/thermal-image-dataset-person-detection-uniri-tid)) and BU-TIV ([page](https://csr.bu.edu/BU-TIV/BUTIV.html)) answered as live but their contents were not read.
- The search budget ended before a final sweep, so thermal drone person sets released in late 2025 or 2026 other than ForestPersonsIR and the ARH collection may be missing.

## 2. RGB-from-drone person datasets (VisDrone, UAVDT, Okutama-Action, TinyPerson, AU-AIR, Stanford Drone, SeaDronesSee, HERIDAL, SARD, AFO, UAV-Human, MOBDrone, Semantic Drone Dataset, DroneCrowd); which carry occlusion labels?

### Takeaway

VisDrone is the largest general source and carries a three-level occlusion flag per box; Okutama-Action (10-45 m, 45 or 90 degrees) and AU-AIR (5-30 m, 45-90 degrees) are closest to the patrol geometry, and NOMAD is the one set built around occlusion, with ten visibility levels for people hiding at 10-90 m. UAVDT has vehicles only, DroneCrowd has head points only, and the official AU-AIR, HERIDAL and SeaDronesSee hosts were dead or unreachable on 2026-12-07.

### Cited Findings

**VisDrone (DET / VID / MOT)**
- 288 video clips (261,908 frames) and 10,209 static images with more than 2.6 million boxes, collected in 14 cities in China — [GitHub](https://github.com/VisDrone/VisDrone-Dataset)
- Person classes: "pedestrian" for people standing or walking and "people" for other poses; each box also has truncation and occlusion fields, occlusion being 0 (none), 1 (1-50%) or 2 (50-100%) — [arXiv 1804.07437](https://arxiv.org/abs/1804.07437); [DET toolkit](https://github.com/VisDrone/VisDrone2018-DET-toolkit)
- Annotation: one txt line per box, `bbox_left,bbox_top,bbox_width,bbox_height,score,object_category,truncation,occlusion`; VID and MOT add frame and target ids — [DET toolkit](https://github.com/VisDrone/VisDrone2018-DET-toolkit)
- Download: Google Drive and Baidu links in the repository, no registration; DET train 1.44 GB, val 0.07 GB, test-dev 0.28 GB; VID train 7.53 GB; MOT train 7.53 GB — [GitHub](https://github.com/VisDrone/VisDrone-Dataset); [DET train file](https://drive.google.com/file/d/1a2oHjcEcwXP8oUF95qiwrqzACb2YlUhn/view?usp=sharing)
- Access caveat observed on 2026-12-07: anonymous download requests from the research machine for the DET train and DET val files on Google Drive returned Google's "Quota exceeded, too many users have viewed or downloaded this file recently" page; the same page came back for the RGBTDronePerson, VTUAV-det and NOMAD label files but not for the WiSARD archive, so the limit may sit on anonymous access from that network rather than on VisDrone itself — [DET train file](https://drive.google.com/file/d/1a2oHjcEcwXP8oUF95qiwrqzACb2YlUhn/view?usp=sharing); [DET val file](https://drive.google.com/file/d/1bxK5zgLn0_L8x276eKkuYA_FzwCIjb59/view?usp=sharing)
- Licence: none in the repository; a Hugging Face mirror card states CC BY-NC-SA 3.0 with copyright held by the AISKYEYE team at Tianjin University, while the same card's tag reads cc-by-sa-3.0 — [mirror card](https://huggingface.co/datasets/Voxel51/VisDrone2019-DET)
- Papers: Zhu et al., "Detection and Tracking Meet Drones Challenge", IEEE TPAMI 2021 — [arXiv 2001.06303](https://arxiv.org/abs/2001.06303); earlier challenge description — [arXiv 1804.07437](https://arxiv.org/abs/1804.07437)

**UAVDT**
- 100 sequences, about 80k frames at 1080x540, vehicles only (car, truck, bus; about 0.84M boxes) with occlusion, out-of-view and altitude attributes; "research purpose only" — [project page](https://sites.google.com/view/grli-uavdt/); Du et al., ECCV 2018 — [arXiv 1804.00518](https://arxiv.org/abs/1804.00518)

**Okutama-Action**
- 43 fully annotated sequences, 77,365 frames at 3840x2160 and 30 fps, from two DJI Phantom 4 drones over a baseball field in Okutama, Japan; altitude 10-45 m, camera angle 45 or 90 degrees; 12 action classes, up to 9 actors per scenario; boxes annotated at 10 fps and interpolated — [arXiv 1706.03038](https://arxiv.org/abs/1706.03038)
- Download: public Dropbox folder (opened without a login wall on 2026-12-07) with 1280x720 frames + labels or 4K videos + labels; no licence is stated — [GitHub](https://github.com/miquelmarti/Okutama-Action); [Dropbox folder](https://www.dropbox.com/scl/fo/9qvpsb3fsamvqzsa12149/APTyV-f01XLnJ0WFpZSBLOE?rlkey=7u7131amaul29amyr4jbnnu03&dl=0)
- Paper: Barekatain, Marti, Shih, Murray, Nakayama, Matsuo, Prendinger, "Okutama-Action: An Aerial View Video Dataset for Concurrent Human Action Detection", CVPR Workshops 2017 — [arXiv 1706.03038](https://arxiv.org/abs/1706.03038)

**TinyPerson**
- 1,610 images with 72,651 boxes of people at sea and on beaches, taken from Internet videos; mean absolute size (square root of box area) 18.0 px with standard deviation 17.4 px — [arXiv 1912.10664](https://arxiv.org/abs/1912.10664)
- Download: [Google Drive](https://drive.google.com/open?id=1KrH9uEC9q4RdKJz-k34Q6v5hRewU5HOw), Baidu, or the lab page — [GitHub](https://github.com/ucas-vg/PointTinyBenchmark/tree/TinyBenchmark)
- Paper: Yu, Gong, Jiang, Ye, Han, "Scale Match for Tiny Person Detection", WACV 2020 — [arXiv 1912.10664](https://arxiv.org/abs/1912.10664)

**AU-AIR**
- 32,823 labelled frames (1920x1080) with 132,034 instances in eight classes including person; Parrot Bebop 2 at 5-30 m with camera angles of 45-90 degrees; every frame carries flight data (time, GPS, altitude, IMU, velocity) — [arXiv 2001.11737](https://arxiv.org/abs/2001.11737)
- Paper: Bozcan, Kayacan, "AU-AIR: A Multi-modal Unmanned Aerial Vehicle Dataset for Low Altitude Traffic Surveillance", ICRA 2020 — [arXiv 2001.11737](https://arxiv.org/abs/2001.11737)

**Stanford Drone Dataset**
- Eight campus scenes filmed from directly above, with tracks for pedestrians, bicyclists, skateboarders, carts, cars and buses; one zip of about 69 GB; CC BY-NC-SA 3.0, commercial use by contacting the authors — [project page](https://cvgl.stanford.edu/projects/uav_data/); the zip address given there is http://vatic2.stanford.edu/stanford_campus_dataset.zip, whose host timed out on 2026-12-07 (link not verified)
- Counted elsewhere as 930K images with 11M boxes at about 80 m — [arXiv 2304.05417](https://arxiv.org/abs/2304.05417)
- Paper: Robicquet, Sadeghian, Alahi, Savarese, "Learning Social Etiquette: Human Trajectory Understanding in Crowded Scenes", ECCV 2016 — [project page](https://cvgl.stanford.edu/projects/uav_data/)

**SeaDronesSee**
- Over 54,000 frames with 400,000 instances of people and boats in open water, altitude 5-260 m and viewing angle 0-90 degrees with metadata, frames from 3840x2160 to 5456x3632 — [arXiv 2105.01922](https://arxiv.org/abs/2105.01922)
- Tracks: object detection v2 with 8,930 train / 1,547 val / 3,750 test images; multi-object tracking with 22 clips and 54,105 frames; data licence CC0 1.0 — [GitHub](https://github.com/Ben93kie/SeaDronesSee)
- Paper: Varga, Kiefer, Messmer, Zell, "SeaDronesSee: A Maritime Benchmark for Detecting Humans in Open Water", WACV 2022 — [arXiv 2105.01922](https://arxiv.org/abs/2105.01922)

**HERIDAL, SARD, AFO (search and rescue)**
- HERIDAL is listed in a 2026 comparison as 1,600 forest images with 3,194 annotations, top-down view, no occlusion or pose labels — [arXiv 2603.02541](https://arxiv.org/abs/2603.02541); a community copy is listed on Roboflow Universe, but that page returns 403 to automated requests, so it is link not verified — [Roboflow](https://universe.roboflow.com/sar-datasets/heridal-dhyqp)
- SARD: 1,981 images of actors in poses (standing, walking, running, sitting, lying, not defined) plus a "Corr" extension with simulated weather; 4.43 GB; CC BY 4.0 but behind IEEE DataPort login/subscription; DOI 10.21227/ahxm-k331 — [IEEE DataPort](https://ieee-dataport.org/documents/search-and-rescue-image-dataset-person-detection-sard); paper Sambolek and Ivasic-Kos, IEEE Access 2021 — [doi 10.1109/ACCESS.2021.3063681](https://doi.org/10.1109/ACCESS.2021.3063681)
- AFO: 3,647 images from 50 drone clips with 39,991 objects on water, 1280x720 to 3840x2160; CC BY-NC-SA 3.0 — [dataset card](https://huggingface.co/datasets/Voxel51/AFO-Aerial_Floating_Objects); [Kaggle](https://www.kaggle.com/datasets/jangsienicajzkowy/afo-aerial-dataset-of-floating-objects); paper Gasienica-Jozkowy, Knapik, Cyganek, Integrated Computer-Aided Engineering 2021 — [doi 10.3233/ICA-210649](https://doi.org/10.3233/ICA-210649)

**UAV-Human**
- 67,428 video sequences of 119 subjects and 155 actions, plus 22,476 pose frames, 41,290 re-identification frames of 1,144 identities and 22,263 attribute frames; RGB, depth and IR (640x576), fisheye, and a night-vision camera (640x480, colour by day and grey-scale at night); hovering height 2-8 m; subjects consented to release for non-commercial research and academic use — [arXiv 2104.00946](https://arxiv.org/abs/2104.00946)
- Download through the project site linked from the repository — [GitHub](https://github.com/SUTDCV/UAV-Human); [project site](https://sutdcv.github.io/uav-human-web/)
- Paper: Li, Liu, Zhang, Ni, Wang, Li, "UAV-Human: A Large Benchmark for Human Behavior Understanding with Unmanned Aerial Vehicles", CVPR 2021 — [arXiv 2104.00946](https://arxiv.org/abs/2104.00946)

**MOBDrone**
- 66 clips, 126,170 Full HD frames, more than 180K boxes of which over 113K are persons in water, altitude 10-60 m, COCO JSON; images.zip 243.0 GB and videos 5.5 GB (248.6 GB in total); CC BY 4.0 — [Zenodo](https://zenodo.org/records/5996890); [project page](https://aimh.isti.cnr.it/dataset/mobdrone/); paper Cafarelli et al. — [arXiv 2203.07973](https://arxiv.org/abs/2203.07973)

**Semantic Drone Dataset**
- 400 public training images at 6000x4000 taken straight down from 5-30 m, pixel labels for 20 classes including person plus person boxes; non-commercial use, no redistribution — [project page](https://ivc.tugraz.at/research-project/semantic-drone-dataset/); [download](https://cloud.tugraz.at/index.php/s/csxYfaKmie6LyqA)

**DroneCrowd**
- 112 clips, 33,600 frames at 1920x1080, 4.8 million head points and 20,800 trajectories (points, not boxes) — [GitHub](https://github.com/VisDrone/DroneCrowd); Wen et al., CVPR 2021 — [arXiv 2105.02440](https://arxiv.org/abs/2105.02440)

**Sets beyond the requested list**
- NOMAD: 100 actors each walking, lying and hiding; 42,825 frames of 5472x3078 taken at five distances from 10 to 90 m; every box carries one of 10 visibility levels (share of the body visible); CC BY 4.0; public Google Drive folder with sub-folders for annotations, images, labels, videos and zip files — [arXiv 2309.09518](https://arxiv.org/abs/2309.09518); [GitHub](https://github.com/ArtRuss/NOMAD); [Drive folder](https://drive.google.com/drive/folders/1zRiOzedR-PzO1bps5I1vb6jtVoQHFWzg?usp=share_link). Paper: Russell Bernal, Scheirer, Cleland-Huang, WACV 2024 — [arXiv 2309.09518](https://arxiv.org/abs/2309.09518)
- Manipal-UAV: 33 videos, 13,462 images at 1280x720, 153,112 person instances, heights 10-50 m plus low-light footage; COCO JSON and txt labels; academic use only; access by MS Form plus e-mail — [GitHub](https://github.com/Akshathakrbhat/Manipal-UAV-Person-Dataset); [form](https://forms.office.com/r/qHy7yMbZwK)
- P-DESTRE: over 14 million boxes with identities, 4K video at 30 fps filmed at 5.5-6.7 m with camera pitch 45-90 degrees; per-frame txt labels (frame, subject id, box, head pose, soft attributes) — [arXiv 2004.02782](https://arxiv.org/abs/2004.02782); videos 38.9 GB and cropped regions 30.5 GB as direct files, CC BY-NC-SA 4.0 — [download page](https://p-destre.di.ubi.pt/download.html); [videos](https://p-destre.di.ubi.pt/datasets/dataset.tar); [crops](https://p-destre.di.ubi.pt/datasets/rois.zip). Paper: Kumar, Yaghoubi, Das, Harish, Proenca, IEEE TIFS 2021 — [arXiv 2004.02782](https://arxiv.org/abs/2004.02782)
- ForestPersons (RGB): 96,482 images and 204,078 boxes of people under forest canopy at 1.5-2.0 m camera height, with visibility (20/40/70/100) and pose labels; 47.6 GB; gated, CC BY-NC-SA 4.0 — [Hugging Face](https://huggingface.co/datasets/etri/ForestPersons); Kim et al., ICLR 2026 — [arXiv 2603.02541](https://arxiv.org/abs/2603.02541)
- MAVREC: about 2.5 hours and over 0.5M frames with 1.1M boxes in 10 classes, synchronized ground and drone views; gated on Hugging Face, CC BY 4.0 — [Hugging Face](https://huggingface.co/datasets/rjccv/MAVREC); CVPR 2024 — [arXiv 2312.04548](https://arxiv.org/abs/2312.04548)
- AI-TOD: 28,036 aerial images with 700,621 instances in 8 classes, mean object size 12.8 px; has to be rebuilt from xView plus a Drive package; CC BY-NC-SA 4.0 — [GitHub](https://github.com/jwwangchn/AI-TOD)
- C2A: 10,215 composite disaster images with over 360,000 pasted human instances in five poses — [GitHub](https://github.com/Ragib-Amin-Nihal/C2A); [arXiv 2408.04922](https://arxiv.org/abs/2408.04922)
- Smaller sets: EPFL Mini-drone (38 Full HD clips of a parking lot with body boxes) — [EPFL](https://www.epfl.ch/labs/mmspg/downloads/mini-drone/); AeroScapes (3,269 720p images from 5-50 m with masks for 11 classes) — [GitHub](https://github.com/ishann/aeroscapes); Lacmus Drone Dataset (search-and-rescue pedestrians, Mail.ru cloud) — [GitHub](https://github.com/lacmus-foundation/lacmus)
- Night-time RGB from drones (single-target tracking boxes): NAT2021 has 180 test sequences (141k frames) and 1,400 unlabelled training sequences (276k frames) from a DJI Mavic Air 2, with persons among the targets — [NAT2021](https://vision4robotics.github.io/NAT2021/); DarkTrack2021 has 110 night sequences and 100K frames — [DarkTrack2021](https://darktrack2021.netlify.app/); UAVDark135 has 135 sequences — [GitHub](https://github.com/vision4robotics/ADTrack_v2)

**Which sets label people half-hidden by structures**
- Graded or flagged occlusion per box: VisDrone (3 levels) — [DET toolkit](https://github.com/VisDrone/VisDrone2018-DET-toolkit); NOMAD (10 visibility levels) — [arXiv 2309.09518](https://arxiv.org/abs/2309.09518); ForestPersons (4 visibility levels) — [Hugging Face](https://huggingface.co/datasets/etri/ForestPersons); NII-CU (binary) — [project page](https://www.nii-cu-multispectral.org/); BIRDSAI (binary column) — [LILA page](https://lila.science/datasets/conservationdrones); MONET (occluded flag) — [arXiv 2304.05417](https://arxiv.org/abs/2304.05417); VT-MOT (heavy-occlusion labels) — [GitHub README](https://github.com/wqw123wqw/PFTrack)
- Explicitly without occlusion labels: HERIDAL, WiSARD and SARD — [arXiv 2603.02541](https://arxiv.org/abs/2603.02541)

### Inferences

- For "people half-hidden by structures", NOMAD and ForestPersons are the only sets where the hidden share is graded finely enough to build a curriculum; in both the occluders are mostly vegetation and terrain, so walls, vehicles and containers would still have to come from own data or synthetic renders.
- Okutama-Action, AU-AIR, Manipal-UAV (10-50 m) and P-DESTRE (5.5-6.7 m) bracket the 15-22 m patrol altitude; frames from 4K sources must be downscaled or tiled to bring persons into the 10-60 px range of a 640x480 camera.
- VisDrone's licence position is unclear enough (no licence in the official repository, non-commercial wording on a mirror) that it should be treated as non-commercial.
- The night-time tracking sets (NAT2021, DarkTrack2021, UAVDark135) give only one box per frame, so they are useful as low-light imagery for pseudo-labelling rather than as detection ground truth.

### Gaps

- AU-AIR: the official page (bozcani.github.io/auairdataset) now redirects to a 404 and the GitHub repository is gone; download link not verified.
- HERIDAL: official page (ipsar.fesb.unist.hr) unreachable, link not verified; the usual figures of about 1,650 images of roughly 4000x3000 taken at 40-65 m, and its original paper citation, were not confirmed from a primary source.
- SeaDronesSee: the data server (seadronessee.cs.uni-tuebingen.de) was unreachable on 2026-12-07; registration is reportedly required.
- TinyPerson, Okutama-Action and UAV-Human: licence terms not found (UAV-Human's site is script-rendered and its terms were not read); Okutama, NOMAD, TinyPerson and Manipal-UAV download sizes not verified.
- P-DESTRE identity count differs inside the arXiv paper (261 in the text, 253 in its comparison table); the count on the project page was not extracted.
- Stanford Drone Dataset: the zip host (vatic2.stanford.edu) timed out on 2026-12-07, so the download itself is link not verified even though the project page is live.
- Typical person pixel sizes are not stated for VisDrone, Okutama-Action, AU-AIR, NOMAD or Manipal-UAV.
- Roboflow Universe listings could not be inspected (403), so community drone-person sets hosted there are not covered.

## 3. Ground-level thermal/multispectral pedestrian sets for pre-training (LLVIP, KAIST, FLIR ADAS, CVC-14, M3FD, SMOD, UTokyo) and their licence terms

### Takeaway

FLIR ADAS v2 is the best-matched ground-level source: its thermal frames are 640x512 and its 67k person boxes have a measured median height of 21-26 px, more than three quarters of them inside 10-60 px, in a direct 11.8 GB download whose terms page is currently a dead link. LLVIP (raised street cameras at night) and KAIST (95k pairs with occlusion labels) are the other practical sources but are non-commercial, and LTD is the one large fixed-camera thermal set under CC BY 4.0.

### Cited Findings

- **LLVIP**: 15,488 aligned visible-infrared pairs from a binocular camera at 26 street locations between 18:00 and 22:00, pedestrians labelled, taken from a surveillance viewpoint; original resolution 1920x1080 visible and 1280x720 infrared — [arXiv 2108.10831](https://arxiv.org/abs/2108.10831). Download from [Google Drive](https://drive.google.com/file/d/1VTlT3Y7e1h-Zsne4zahjx5q0TK2ClMVv/view?usp=sharing) or Baidu; free for non-commercial purposes only — [GitHub](https://github.com/bupt-ai-cz/LLVIP). Paper: Jia, Zhu, Li, Tang, Zhou, ICCV Workshops 2021 — [arXiv 2108.10831](https://arxiv.org/abs/2108.10831)
- **KAIST Multispectral Pedestrian**: 95k colour-thermal pairs (640x480, 20 Hz) taken from a vehicle by day and night, all annotated (person, people, cyclist) — [project page](https://soonminhwang.github.io/rgbt-ped-detection/); 103,128 annotations of 1,182 pedestrians with occlusion labels; full set 36.32 GB; CC BY-NC-SA 4.0 — [GitHub](https://github.com/SoonminHwang/rgbt-ped-detection). Paper: Hwang, Park, Kim, Choi, Kweon, "Multispectral Pedestrian Detection: Benchmark Dataset and Baseline", CVPR 2015 — [project page](https://soonminhwang.github.io/rgbt-ped-detection/)
- **FLIR ADAS v2**: thermal person boxes 50,478 (train) + 4,470 (val), visible person boxes 35,007 + 3,223; only the non-occluded parts of objects were annotated; the README refers to terms of service at a flir.com address — [README](https://adas-dataset-v2.flirconservator.com/dataset/README.txt). Direct download of 11.8 GB without registration (live) — [FLIR_ADAS_v2.zip](https://adas-dataset-v2.flirconservator.com/dataset/full/FLIR_ADAS_v2.zip). Measured in this session from the three thermal coco.json files inside the zip (read through HTTP range requests): all thermal frames are 640x512 (10,742 train, 1,144 val, 3,749 video-test images); person boxes 50,478 / 4,470 / 12,323; train person box height percentiles 5/25/50/75/95 = 9/16/26/46/105 px (median width 10 px), with 6% under 10 px high, 49% at 10-30 px, 28% at 30-60 px and 16% larger; the video-test split is smaller still (median 21 px) — [FLIR_ADAS_v2.zip](https://adas-dataset-v2.flirconservator.com/dataset/full/FLIR_ADAS_v2.zip)
- **CVC-14**: visible + far-infrared day/night pedestrian sequences described in Gonzalez et al., "Pedestrian Detection at Day/Night Time with Visible and FIR Cameras: A Comparison", Sensors 2016, 16(6), 820 — [MDPI](https://www.mdpi.com/1424-8220/16/6/820)
- **M3FD**: 4,200 aligned infrared-visible pairs at 1024x768 with 34,407 labels in 6 classes including People; public Google Drive; no licence stated — [GitHub](https://github.com/JinyuanLiu-CV/TarDAL); [Drive folder](https://drive.google.com/drive/folders/1H-oO7bgRuVFYDcMGvxstT1nmy0WF_Y_6?usp=sharing). Paper: Liu et al., CVPR 2022 — [arXiv 2203.16220](https://arxiv.org/abs/2203.16220)
- **SMOD**: 8,676 pairs with 8,042 pedestrians, 10,478 riders, 6,501 bicycles and 6,422 cars, with occlusion degree annotated; introduced with the AMFD paper — [arXiv 2405.12944](https://arxiv.org/abs/2405.12944); hosted on Kaggle, listed as CC BY-NC-SA 4.0 — [Kaggle](https://www.kaggle.com/datasets/zizhaochen6/sjtu-multispectral-object-detection-smod-dataset)
- **UTokyo multispectral**: RGB, near-infrared, mid-infrared and far-infrared images of traffic scenes for object detection; public Google Drive — [project page](https://www.mi.t.u-tokyo.ac.jp/static/projects/mil_multispectral/); [Drive folder](https://drive.google.com/drive/folders/1YtEMiUC8sC0iL9rONNv96n5jWuIsWrVY?usp=sharing); 7.5k frames in total with 1.6k training and 1.4k test images per a later comparison — [NII-CU page](https://www.nii-cu-multispectral.org/). Paper: Karasawa, Watanabe, Ha, Tejero-De-Pablos, Ushiku, Harada, "Multispectral Object Detection for Autonomous Vehicles", ACM Multimedia 2017 Thematic Workshops — [project page](https://www.mi.t.u-tokyo.ac.jp/static/projects/mil_multispectral/)
- **SCUT FIR Pedestrian**: about 211k frames, 477k boxes and 7k pedestrians according to a survey — [arXiv 2401.07801](https://arxiv.org/abs/2401.07801)
- **LTD (Long-term Thermal Drift)**: a fixed thermal camera over the Aalborg harbourfront; the annotated subset has 1,689 clips, 1,069,247 frames and 6,868,067 boxes with track ids in classes human, bicycle, motorcycle and vehicle; CC BY 4.0 — [dataset page](https://vap.aau.dk/ltd/); [Kaggle](https://www.kaggle.com/datasets/ivannikolov/longterm-thermal-drift-dataset)
- **CAMEL**: 30 visual + infrared sequences for multi-object detection and tracking, annotation lines of frame, track id, class, x, y, width, height, per-sequence Dropbox links; Gebhardt and Wolf, AVSS 2018 — [dataset page](https://camel.ece.gatech.edu/)
- **OSU Thermal Pedestrian (OTCBVS)**: 10 sequences, 284 frames at 360x240 — [comparison paper](https://www.cs.bu.edu/fac/betke/papers/Wu-etal-PBVS-2014.pdf); [benchmark page](http://vcipl-okstate.org/pbvs/bench/)

### Inferences

- Street-level sets teach "warm upright person against cooler background" but not the foreshortened body seen from 20-50 degrees down; LLVIP and LTD, both from raised fixed cameras, are closer in viewpoint than the vehicle-mounted KAIST, FLIR, CVC-14, SMOD and UTokyo sets.
- FLIR ADAS v2 is nevertheless the closest in sensor format and person scale (640x512, median person height 26 px, narrow boxes about 10 px wide), so it can be mixed in at native resolution; its upright side-on aspect ratio is what differs from an oblique aerial view.
- For a model that may be used commercially, LTD and FLIR ADAS v2 (subject to reading FLIR's terms) are the only ground-level thermal options here that are not explicitly non-commercial.

### Gaps

- FLIR ADAS v2: the terms page named in the README (flir.com/oem/adas/adas-dataset-agree/) returned 404, so commercial-use terms are not verified.
- CVC-14: the host (adas.cvc.uab.es) was unreachable; link not verified, size and licence not verified.
- SCUT FIR: the GitHub repository (SCUT-CV/SCUT_FIR_Pedestrian_Dataset) returns 404; link not verified.
- UTokyo: licence and person-box counts not verified.
- LYNRED-MDS (4,000 RGB-infrared pairs, [arXiv 2607.01871](https://arxiv.org/abs/2607.01871)): no download location found.
- KAIST and LLVIP person pixel sizes were not extracted.

## 4. Near-infrared (active IR illumination / night-vision, monochrome) person datasets

### Takeaway

No public drone-borne person-detection set recorded with active near-infrared illumination was found; the only drone data of that kind is the night-vision stream inside UAV-Human, which is labelled for actions rather than detection. On the ground, NIRPed is the one large active-NIR pedestrian set, and NightOwls, often suggested for this purpose, is a visible-light night set.

### Cited Findings

- **NIRPed**: night driving recorded with a narrowband near-infrared camera and NIR lamps plus LiDAR; 146k pedestrian annotations; about 150 GB in three parts on ScienceDB, with a mini version in the repository; the repository states CC BY 4.0 — [GitHub](https://github.com/XiaobiaoDai/NIRPed); [ScienceDB](https://doi.org/10.57760/sciencedb.010h2); contradicted by the IEEE DataPort listing, which carries non-commercial and no-redistribution terms — [IEEE DataPort](https://ieee-dataport.org/documents/nirped). Paper: Dai et al., IEEE Transactions on Intelligent Transportation Systems 2023 — [doi 10.1109/TITS.2023.3257079](https://doi.org/10.1109/TITS.2023.3257079)
- **NightOwls**: 279k frames in 40 night sequences from three countries, recorded with an industry-standard (visible-light) camera, with occlusion and pose attributes and track ids; Neumann et al., ACCV 2018 — [paper](https://doi.org/10.1007/978-3-030-20887-5_43); tools at [GitLab](https://gitlab.com/vgg/nightowlsapi); a third-party downscaled copy exists — [Hugging Face mirror](https://huggingface.co/datasets/hieupth/nightowls_384)
- **NightSurveillance**: 20 fixed cameras at 1920x1080 between 17:00 and 05:00, about 38k frames; Wang, Chen, Wang, Liu, Satoh, Liang, Lin, IJCAI 2020 — [IJCAI](https://www.ijcai.org/proceedings/2020/71); Baidu download, academic use only — [GitHub](https://github.com/xiaowang1516/NightSurveillance)
- **UAV-Human night-vision stream**: 640x480 video from a drone at 2-8 m that switches to grey-scale at night — [arXiv 2104.00946](https://arxiv.org/abs/2104.00946)
- **Cross-modality re-identification sets with NIR crops**: SYSU-MM01 (491 identities, 15,792 infrared images from two IR cameras, signed agreement) — [GitHub](https://github.com/wuancong/SYSU-MM01); LLCM (46,767 boxes of 1,064 identities from nine RGB/IR cameras, signed agreement, CVPR 2023) — [GitHub](https://github.com/ZYK100/LLCM); HITSZ-VCM (927 identities, academic use only) — [GitHub](https://github.com/VCM-project233/VCM-HITSZ-data)
- **NIR bands in other sets**: UTokyo multispectral includes a near-infrared band — [project page](https://www.mi.t.u-tokyo.ac.jp/static/projects/mil_multispectral/); SeaDronesSee has a 432-image multispectral subset from a MicaSense RedEdge with an 842 nm band in which swimmers appear bright — [arXiv 2105.01922](https://arxiv.org/abs/2105.01922); IDD-AW has 5,000 RGB-NIR pairs with segmentation labels in adverse weather — [project page](https://iddaw.github.io/)

### Inferences

- With no aerial active-NIR detection data available, the NIR zoom channel will have to be trained from grey-scale conversions of RGB aerial sets, NIRPed for the look of actively lit clothing and skin, and own footage; the re-identification sets supply person crops under real IR illumination and can be pasted or used for a second-stage classifier.
- Passive NIR bands (UTokyo, SeaDronesSee multispectral, IDD-AW) are daylight reflectance images and do not reproduce the fall-off and glare of an on-board illuminator.

### Gaps

- NightOwls: the official site was unreachable, link not verified; its licence was not read.
- NightSurveillance: the pedestrian count is inconsistent between sources (26k vs 93k) and the camera spectrum is not stated.
- No search result for a drone-borne NIR-illuminated or image-intensifier person detection dataset; the search budget ran out before more queries could be tried.

## 5. Synthetic datasets of people from aerial views (Archangel, SynDrone, AirSim/Unreal based, PeopleSansPeople, UAV-Human synthetic parts)

### Takeaway

BIRDSAI's AirSim-W part is the only synthetic thermal aerial human set found, and its humans are mostly under 10 px high; for RGB, Archangel (15-50 m, 45 degree pitch, stand/squat/prone poses) and SynPlay (over 6.5M human instances from UAV, CCTV and UGV cameras) are the most relevant, and SynDrone's 20 m / 30 degree configuration matches the patrol geometry. No synthetic part of UAV-Human was found.

### Cited Findings

- **Archangel**: three subsets with shared position and pose metadata, each target in one of three poses (stand, kneel or squat, prone): Real and Mannequin (UAV circling the targets with altitude and circle radius varied over 15-50 m in 5 m steps, camera pitched 45 degrees; Mannequin has 178.8k images at 1920x1080) and Synthetic (Unity; 4,423.7k images at 512x512, altitude and radius 5-80 m in 5 m steps, various pitch angles); access through the project site after a consent notice and login — [arXiv 2209.00128](https://arxiv.org/abs/2209.00128); [project site](https://a2i2-archangel.vision/). Paper: Shen, Lee, Kwon, Conover, Bhattacharyya, Vale, Gray, Leong, Evensen, Skirlo, IEEE Access 11:80958-80972 (2023) — [arXiv 2209.00128](https://arxiv.org/abs/2209.00128)
- **SynPlay**: 73,892 images at 1920x1080 with over 6.5M human instances, rendered from three UAVs at randomized altitudes, three fixed CCTVs and one roaming ground vehicle (seven viewpoints per sequence), with boxes, instance masks and keypoints; most instances cover only tens of pixels; six Google Drive archives listed on the project page — [project page](https://synplaydataset.github.io/); [arXiv 2408.11814](https://arxiv.org/abs/2408.11814). Paper: Yim, Lee, Eum, Shen, Zhang, Kwon, Bhattacharyya — [arXiv 2408.11814](https://arxiv.org/abs/2408.11814)
- **SynDrone**: CARLA-based, 72k labelled samples at 1920x1080, 28 classes, with boxes, semantic labels, depth and LiDAR; three viewpoints: 20 m at 30 degrees, 50 m at 60 degrees and 80 m at 90 degrees from the horizontal — [arXiv 2308.10491](https://arxiv.org/abs/2308.10491); direct zips per town or as one archive of 113.2 GB (113,221,607,490 bytes reported by the server) — [GitHub](https://github.com/LTTM/Syndrone); [full zip](https://lttm.dei.unipd.it/paper_data/syndrone/syndrone.zip). Paper: Rizzoli, Barbato, Caligiuri, Zanuttigh, ICCV Workshops 2023 — [arXiv 2308.10491](https://arxiv.org/abs/2308.10491)
- **FlyAwareV2**: successor with synthetic and real imagery at 20, 50 and 120 m in sunny, rainy, foggy and night conditions (RGB, depth, semantic labels) — [GitHub](https://github.com/LTTM/FlyAwareV2); [dataset site](https://medialab.dei.unipd.it/paper_data/FlyAwareV2/); [arXiv 2510.13243](https://arxiv.org/abs/2510.13243)
- **SkyScenes**: CARLA-based, 8 map layouts x 5 weather and daytime conditions x 3 altitudes x 4 pitch settings, with semantic, instance (28 classes) and depth labels and extra spawning of humans; MIT licence on the hub — [arXiv 2312.06719](https://arxiv.org/abs/2312.06719); [Hugging Face](https://huggingface.co/datasets/hoffman-lab/SkyScenes). Paper: Khose, Pal, Agarwal, Deepanshi, Hoffman, Chattopadhyay, ECCV 2024 — [arXiv 2312.06719](https://arxiv.org/abs/2312.06719)
- **VALID**: 6,690 images at 20, 50 and 100 m with 30 classes including person, boxes, panoptic labels and depth, with night, fog and snow — [project page](https://sites.google.com/view/valid-dataset)
- **UEMM-Air**: Unreal-based, 120k image sets at 1920x1080 in six modalities (RGB, surface normals, segmentation, depth, IMU parameters and text descriptions; no thermal); the README states CC BY-NC 4.0 — [GitHub](https://github.com/1e12Leon/UEMM-Air); [arXiv 2406.06230](https://arxiv.org/abs/2406.06230)
- **BIRDSAI synthetic part**: 124 thermal-style AirSim-W videos (about 100k frames) of humans and animals, 39.5 GB, CDLA-Permissive 1.0 — [LILA page](https://lila.science/datasets/conservationdrones). Measured in this session from the 124 annotation CSVs inside the zip (read through HTTP range requests; the archive is 42.2 billion bytes with 406,168 image files): 48,068 human boxes and 221,073 animal boxes; human box height percentiles 5/25/50/75/95 = 4/5/8/19/37 px, with 56% under 10 px high, 33% at 10-30 px and 10% at 30-60 px — [simulation zip](https://storage.googleapis.com/public-datasets-lila/conservationdrones/v01/conservation_drones_train_simulation.zip)
- **PeopleSansPeople**: a Unity generator (binaries for macOS and Linux) for labelled synthetic people under domain randomization; code licence Apache-2.0 — [GitHub](https://github.com/Unity-Technologies/PeopleSansPeople); [arXiv 2112.09290](https://arxiv.org/abs/2112.09290)
- **DeepGTAV / DGTA**: tool and data for GTA V aerial rendering with object labels; Kiefer, Ott, Zell — [arXiv 2112.12252](https://arxiv.org/abs/2112.12252); [GitHub](https://github.com/David0tt/DeepGTAV)
- **MOTSynth**: 764 GTA V sequences of 1,800 frames at 1920x1080 with pedestrian boxes, masks and track ids — [MOTChallenge](https://motchallenge.net/data/MOTSynth-MOT-CVPR22/); [arXiv 2108.09518](https://arxiv.org/abs/2108.09518)
- **Composited rather than rendered**: C2A pastes human instances onto disaster scenes — [GitHub](https://github.com/Ragib-Amin-Nihal/C2A); VTSaR's synthetic instances are produced by crop-and-paste compositing — [GitHub](https://github.com/zxq309/VTSaR)

### Inferences

- Archangel's prone and squat poses and exact position metadata address a known night weakness (people lying flat) that no real thermal set labels; it is RGB only, so it helps the RGB and grey-scale channels directly and the thermal channel only through pose and shape priors.
- Because synthetic thermal data is limited to BIRDSAI's simulated videos, whose humans are mostly under 10 px high (median 8 px against 28 px in the real videos), thermal synthetic data at 15-22 m would have to be generated in-house (for example by rendering emissive person meshes) rather than downloaded; only the larger 43% of the simulated human boxes fall in the patrol's size range.
- Three synthetic sets overlap the patrol geometry: Archangel (its altitude and radius grid starts at 5 m synthetic and 15 m real, so 15-22 m altitude at 15-40 m radius gives roughly 20-55 degrees of depression), SynDrone (20 m, 30 degrees) and SynPlay (UAVs at randomized altitudes plus fixed CCTVs); of these only SynDrone and SynPlay download without a login.

### Gaps

- Archangel: the Real subset's image count, the download size and the licence text were not read (login required).
- SynPlay: rendering engine, licence and archive sizes not stated on the pages read; the numeric UAV altitude range and CCTV mounting height were not extracted from the paper.
- SynDrone: licence not confirmed in the README or paper; SkyScenes exact altitude and pitch values not extracted; VALID licence not stated.
- UEMM-Air licence conflict: README says CC BY-NC 4.0 while the hub tag reads apache-2.0 — [Hugging Face](https://huggingface.co/datasets/1e12Leon/UEMM-Air).
- DGTA data host was unreachable; link not verified.
- No synthetic component of UAV-Human was found in its paper or repository.

## 6. Commercial use, and anything withdrawn or ethically retracted

### Takeaway

Commercial use is clearly allowed for HIT-UAV, BIRDSAI, WiSARD, MONET, RGBTDronePerson, IndraEye, NOMAD, MOBDrone, MAVREC, LTD and SeaDronesSee; NII-CU, VTUAV, KAIST, LLVIP, Stanford Drone, P-DESTRE and ForestPersons are non-commercial, and a long tail states no licence at all. None of the drone person-detection sets was found formally retracted, but several official hosts are dead.

### Cited Findings

| Dataset | Licence as stated | Commercial use | Source |
|---|---|---|---|
| HIT-UAV | CC0 1.0 (Zenodo); CC BY 4.0 (GitHub licence file) | yes under either | [Zenodo](https://zenodo.org/records/7633134); [GitHub](https://github.com/suojiashun/HIT-UAV-Infrared-Thermal-Dataset) |
| BIRDSAI (real + synthetic) | CDLA-Permissive 1.0 | yes | [LILA](https://lila.science/datasets/conservationdrones) |
| WiSARD | MIT-style | yes | [WiSARD page](https://sites.google.com/uw.edu/wisard/) |
| MONET | CC BY 4.0 (repository licence file) | yes, with attribution | [GitHub](https://github.com/fabiopoiesi/monet_dataset) |
| RGBTDronePerson | CC BY 4.0 | yes, with attribution | [project page](https://nnnnerd.github.io/RGBTDronePerson/) |
| IndraEye | CC BY 4.0 (README) | yes, with attribution | [GitHub](https://github.com/airl-iisc/IndraEye) |
| NOMAD | CC BY 4.0 | yes, with attribution | [GitHub](https://github.com/ArtRuss/NOMAD) |
| MOBDrone | CC BY 4.0 | yes, with attribution | [Zenodo](https://zenodo.org/records/5996890) |
| MAVREC | CC BY 4.0 (gated) | yes, with attribution | [Hugging Face](https://huggingface.co/datasets/rjccv/MAVREC) |
| LTD | CC BY 4.0 | yes, with attribution | [dataset page](https://vap.aau.dk/ltd/) |
| JKU AOS record | CC BY 4.0 | yes, with attribution | [Zenodo](https://zenodo.org/records/6382373) |
| SeaDronesSee | CC0 1.0 (data) | yes | [GitHub](https://github.com/Ben93kie/SeaDronesSee) |
| SARD | CC BY 4.0, behind DataPort login | yes, with attribution | [IEEE DataPort](https://ieee-dataport.org/documents/search-and-rescue-image-dataset-person-detection-sard) |
| SkyScenes | MIT | yes | [Hugging Face](https://huggingface.co/datasets/hoffman-lab/SkyScenes) |
| NIRPed | CC BY 4.0 (GitHub) vs non-commercial terms (DataPort) | conflicting | [GitHub](https://github.com/XiaobiaoDai/NIRPed); [IEEE DataPort](https://ieee-dataport.org/documents/nirped) |
| NII-CU MAPD | CC BY-NC-SA 3.0 | no (contact authors) | [project page](https://www.nii-cu-multispectral.org/) |
| VTUAV | CC BY-NC 4.0 | no | [project page](https://zhang-pengyu.github.io/DUT-VTUAV/) |
| Stanford Drone Dataset | CC BY-NC-SA 3.0 | no (contact authors) | [project page](https://cvgl.stanford.edu/projects/uav_data/) |
| P-DESTRE | CC BY-NC-SA 4.0 | no | [download page](https://p-destre.di.ubi.pt/download.html) |
| AI-TOD | CC BY-NC-SA 4.0 | no | [GitHub](https://github.com/jwwangchn/AI-TOD) |
| AFO | CC BY-NC-SA 3.0 | no | [dataset card](https://huggingface.co/datasets/Voxel51/AFO-Aerial_Floating_Objects) |
| KAIST | CC BY-NC-SA 4.0 | no | [GitHub](https://github.com/SoonminHwang/rgbt-ped-detection) |
| LLVIP | free for non-commercial purposes | no | [GitHub](https://github.com/bupt-ai-cz/LLVIP) |
| SMOD | CC BY-NC-SA 4.0 (Kaggle listing) | no | [Kaggle](https://www.kaggle.com/datasets/zizhaochen6/sjtu-multispectral-object-detection-smod-dataset) |
| ForestPersons / ForestPersonsIR | CC BY-NC-SA 4.0, gated, ethical-use agreement | no | [Hugging Face](https://huggingface.co/datasets/etri/ForestPersonsIR) |
| Semantic Drone Dataset | non-commercial, no redistribution | no | [project page](https://ivc.tugraz.at/research-project/semantic-drone-dataset/) |
| Manipal-UAV | academic or research purposes only | no | [GitHub](https://github.com/Akshathakrbhat/Manipal-UAV-Person-Dataset) |
| UAVDT | research purpose only | no | [project page](https://sites.google.com/view/grli-uavdt/) |
| UAV-Human | consent covers non-commercial research and academic use | no | [arXiv 2104.00946](https://arxiv.org/abs/2104.00946) |
| LSOTB-TIR | data not under MIT; commercial licence by contact | no | [GitHub](https://github.com/QiaoLiuHit/LSOTB-TIR) |
| Caltech Aerial RGB-Thermal | "non-commercial use only", CC BY-SA 4.0 | no | [GitHub](https://github.com/aerorobotics/caltech-aerial-rgbt-dataset) |
| UEMM-Air | CC BY-NC 4.0 (README) | no | [GitHub](https://github.com/1e12Leon/UEMM-Air) |
| HITSZ-VCM, NightSurveillance | academic use only | no | [GitHub](https://github.com/VCM-project233/VCM-HITSZ-data); [GitHub](https://github.com/xiaowang1516/NightSurveillance) |
| VisDrone | none in official repository; mirror card says CC BY-NC-SA 3.0 | treat as no | [mirror card](https://huggingface.co/datasets/Voxel51/VisDrone2019-DET) |

- Withdrawn: DukeMTMC (campus surveillance, not a drone set) was taken down by its creators in 2019 after reporting on its use, and copies and derivatives kept circulating afterwards — [Duke Chronicle](https://www.dukechronicle.com/article/2019/06/duke-university-facial-recognition-data-set-study-surveillance-video-students-china-uyghur); [CITP blog](https://blog.citp.princeton.edu/2020/10/21/facial-recognition-datasets-are-being-widely-used-despite-being-taken-down-due-to-ethical-concerns-heres-how)
- Consent statements exist for UAV-Human (all subjects consented) and P-DESTRE (volunteers) — [arXiv 2104.00946](https://arxiv.org/abs/2104.00946); [arXiv 2004.02782](https://arxiv.org/abs/2004.02782)
- MONET's licence is permissive but its three SharePoint download links redirected to a Microsoft sign-in page on 2026-12-07 — [GitHub](https://github.com/fabiopoiesi/monet_dataset)
- Gated or agreement-based access rather than open download: ForestPersons (ethical-use agreement) — [Hugging Face](https://huggingface.co/datasets/etri/ForestPersons); Archangel (consent notice and login) — [project site](https://a2i2-archangel.vision/); RGBT-Tiny (request form) — [GitHub](https://github.com/XinyiYing/RGBT-Tiny); Manipal-UAV (form and e-mail) — [GitHub](https://github.com/Akshathakrbhat/Manipal-UAV-Person-Dataset); SYSU-MM01 and LLCM (signed agreements) — [GitHub](https://github.com/wuancong/SYSU-MM01); [GitHub](https://github.com/ZYK100/LLCM)

### Inferences

- A commercially clean thermal training pool can be built from HIT-UAV, BIRDSAI, WiSARD, MONET, RGBTDronePerson and LTD alone; the best geometric match, NII-CU, is non-commercial and would need the authors' permission for commercial use.
- Datasets with no stated licence (listed under Gaps below) default to all rights reserved; they are usable for research experiments but should not be assumed cleared for a product.
- Dead hosts are a practical risk as much as licences: anything still downloadable from the dead-link list in Gaps comes only from third-party mirrors whose terms are unknown.

### Gaps

- No licence stated or found: RGBT-Tiny, VT-MOT, DroneVehicle, DroneRGBT, DVTOD, VTSaR, WIT-UAS, Okutama-Action, TinyPerson, M3FD, UTokyo, VALID, SynPlay, SynDrone, C2A, NAT2021, DarkTrack2021, UAVDark135, CAMEL; FLIR ADAS v2 terms unreadable (404).
- Official links dead or unreachable on 2026-12-07 (not confirmed as withdrawals): AU-AIR, SCUT FIR, ASL-TID, CVC-14, NightOwls site, HERIDAL, SeaDronesSee server, DGTA data host, the Stanford Drone zip host.
- Kaggle-hosted copies (LTD, SMOD, AFO, the HIT-UAV mirror) were only checked as live pages; Kaggle downloads normally need a free account, which was not tested.
- No confirmation was found either way for a takedown of the Oxford Town Centre dataset.
- No formal ethical retraction of any catalogued drone dataset was found, but the search was not exhaustive.

## 7. Ranking: the 8-10 most useful datasets for (a) thermal aerial and (b) RGB aerial small-person detection, with download size and access difficulty

### Takeaway

For thermal, start with NII-CU (9.1 GB, direct, non-commercial) and add WiSARD (40.5 GB) and BIRDSAI (3.7 GB real), whose measured person sizes fall in the 10-60 px band, then HIT-UAV (0.8 GB, persons 12-30 px) and RGBTDronePerson; none of these needs registration, whereas MONET's SharePoint links currently lead to a Microsoft sign-in page. For RGB, VisDrone-DET (1.8 GB), Okutama-Action and NOMAD are the first three, with AU-AIR desirable but currently without a working official link.

### Cited Findings

(a) Thermal aerial small-person detection

| Rank | Dataset | Why it ranks here | Download size | Access | Source |
|---|---|---|---|---|---|
| 1 | NII-CU MAPD | 20-50 m, 45 degrees down, Vue Pro 640 White Hot 640x512; 18.7k persons; occlusion flag | 9.1 GB | direct Dropbox; CC BY-NC-SA 3.0 | [project page](https://www.nii-cu-multispectral.org/) |
| 2 | WiSARD | 29.9k thermal images at 640x512 (24.1k with labels), 20-120 m, snow, forest, dawn and dusk; measured median person height 27 px, 88% of boxes at 10-60 px | 40.54 GB (43.5 billion bytes) | direct Google Drive, served anonymously on 2026-12-07; MIT-style | [WiSARD page](https://sites.google.com/uw.edu/wisard/) |
| 3 | BIRDSAI | night, 34,645 human boxes with track ids and occlusion flag; measured median height 28 px, 92% at 10-60 px; synthetic part | 3.7 GB real + 39.5 GB synthetic | direct; CDLA-Permissive | [LILA](https://lila.science/datasets/conservationdrones) |
| 4 | HIT-UAV | 12,312 persons at 640x512, 78% at night; measured median height 19 px, 93% at 10-30 px; altitude and angle in file names | 0.81 GB | direct Zenodo or GitHub; CC0 / CC BY 4.0 | [Zenodo](https://zenodo.org/records/7633134) |
| 5 | RGBTDronePerson (+ VTUAV-det) | 70,880 instances, most under 20 px; paired RGB; label JSONs downloadable separately | not verified | direct Google Drive or Baidu (Drive quota page met on 2026-12-07, see Gaps); CC BY 4.0 | [project page](https://nnnnerd.github.io/RGBTDronePerson/) |
| 6 | MONET | 53K frames, 162K boxes with identities, 20-130 m, rural scenes, flight metadata | not verified | SharePoint links led to a Microsoft sign-in page on 2026-12-07; CC BY 4.0 | [GitHub](https://github.com/fabiopoiesi/monet_dataset) |
| 7 | RGBT-Tiny | 93K frames, over 81% of objects under 16x16 px, track ids | not verified | request form; no licence stated | [GitHub](https://github.com/XinyiYing/RGBT-Tiny) |
| 8 | VT-MOT | 401k frame pairs, 3.99M boxes, drone and surveillance views, occlusion labels | not verified (25 archive parts) | direct Google Drive; no licence stated | [GitHub](https://github.com/wqw123wqw/PFTrack) |
| 9 | WIT-UAS | Boson 640x512 pitched 30 degrees; 2,062 labelled images | not verified | script download; no licence stated | [GitHub](https://github.com/castacks/WIT-UAS-Dataset) |
| 10 | ForestPersonsIR | 79,990 boxes of partly hidden people; ground-level | 0.58 GB | gated (automatic); CC BY-NC-SA 4.0 | [Hugging Face](https://huggingface.co/datasets/etri/ForestPersonsIR) |
| extra | FLIR ADAS v2 (ground-level complement) | 640x512 thermal, 67,271 person boxes, measured median height 21-26 px, over three quarters at 10-60 px | 11.8 GB | direct; terms page dead | [FLIR_ADAS_v2.zip](https://adas-dataset-v2.flirconservator.com/dataset/full/FLIR_ADAS_v2.zip) |

(b) RGB aerial small-person detection

| Rank | Dataset | Why it ranks here | Download size | Access | Source |
|---|---|---|---|---|---|
| 1 | VisDrone (DET, then VID/MOT) | largest general set; pedestrian and people classes; 3-level occlusion | DET 1.8 GB; VID and MOT train 7.53 GB each | direct Google Drive or Baidu (Drive quota page met on 2026-12-07, see Gaps); licence unclear (mirror says non-commercial) | [GitHub](https://github.com/VisDrone/VisDrone-Dataset) |
| 2 | Okutama-Action | 10-45 m, 45 or 90 degrees, 77k frames of people only | not verified | direct Dropbox; no licence stated | [GitHub](https://github.com/miquelmarti/Okutama-Action) |
| 3 | NOMAD | people hiding, 10 visibility levels, 10-90 m | not verified | direct Google Drive; CC BY 4.0 | [GitHub](https://github.com/ArtRuss/NOMAD) |
| 4 | Manipal-UAV | 153,112 persons at 10-50 m incl. low light | not verified | form + e-mail; academic only | [GitHub](https://github.com/Akshathakrbhat/Manipal-UAV-Person-Dataset) |
| 5 | AU-AIR | 5-30 m, 45-90 degrees, flight data per frame | not verified | official link dead | [arXiv 2001.11737](https://arxiv.org/abs/2001.11737) |
| 6 | TinyPerson | 72,651 persons, mean size 18 px | not verified | direct Google Drive; licence not found | [GitHub](https://github.com/ucas-vg/PointTinyBenchmark/tree/TinyBenchmark) |
| 7 | P-DESTRE | 5.5-6.7 m, 45-90 degrees, over 14M boxes with identities | 38.9 GB videos | direct; CC BY-NC-SA 4.0 | [download page](https://p-destre.di.ubi.pt/download.html) |
| 8 | MOBDrone | over 113K person boxes at 10-60 m (water scenes) | 248.6 GB | direct Zenodo; CC BY 4.0 | [Zenodo](https://zenodo.org/records/5996890) |
| 9 | SeaDronesSee | 400,000 instances, 5-260 m, angle metadata | not verified | server unreachable, registration; CC0 | [GitHub](https://github.com/Ben93kie/SeaDronesSee) |
| 10 | Stanford Drone Dataset | long top-down tracks of pedestrians | about 69 GB | direct, but the zip host timed out on 2026-12-07; CC BY-NC-SA 3.0 | [project page](https://cvgl.stanford.edu/projects/uav_data/) |

### Inferences

- The ranking weights, in order: match to the patrol geometry and sensor, number of person boxes in the 10-60 px range, ease of download, then licence. It is my judgement, not a published benchmark.
- A workable thermal recipe is to pre-train on the permissive pool (WiSARD, BIRDSAI, HIT-UAV, RGBTDronePerson, MONET if its links can be opened, optionally LTD and FLIR ADAS v2 from the ground) and fine-tune on NII-CU plus own frames, since NII-CU alone is one site in one season and will not generalise by itself.
- WiSARD, BIRDSAI, HIT-UAV and FLIR ADAS v2 can be used at native resolution: all four are (or include) 640x512 frames and their measured person heights centre on 19-28 px, inside the patrol's 10-60 px range, so no rescaling is needed to match target scale.
- For RGB, VisDrone-DET plus Okutama-Action and NOMAD covers scale, oblique low-altitude views and occlusion in under roughly 50 GB of downloads; MOBDrone and Stanford Drone cost far more disk for scenes (open water, straight-down campus) that are further from a patrol.
- Synthetic sets worth adding after the real ones: SynPlay and Archangel for RGB poses including prone, SynDrone for the 20 m / 30 degree view, and BIRDSAI simulated videos for thermal, bearing in mind that most of their humans are under 10 px high.

### Gaps

- Download sizes marked "not verified" were not shown on the pages read (Google Drive, SharePoint and Dropbox folders do not expose totals without a browser session).
- The Google Drive quota pages met on 2026-12-07 (VisDrone DET files, RGBTDronePerson, VTUAV-det and NOMAD label files; not WiSARD) are a snapshot from one machine; they may clear within a day, may not affect signed-in users, and their cause was not established, so "direct Google Drive" in the tables means no form or login is required, not that the download was completed here.
- Measured person-size statistics exist only for BIRDSAI, WiSARD (sample), HIT-UAV and FLIR ADAS v2; the other rankings rest on stated altitudes and the authors' descriptions.
- No ranking evidence comes from a head-to-head transfer experiment; no paper was found that compares these sets as pre-training sources for a 15-22 m thermal patrol view.
- The session's web-search budget was exhausted, so the catalog may miss sets published in the second half of 2026.

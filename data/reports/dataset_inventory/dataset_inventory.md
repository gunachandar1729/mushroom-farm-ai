# External dataset inventory

This report is an inventory only. It does not extract archives, alter source data,
train models, or claim any performance improvement.

## Archive discovery

Searched roots: `D:\download`.

- **Mushroom Image Dataset (Bangladesh, 2024).zip:** `candidate_found`
  - `D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip` (940534199 bytes; partial=False)
- **Mushroom Disease Dataset (Healthy, Single Infected).zip:** `candidate_found`
  - `D:\download\Mushroom Disease Dataset (Healthy, Single Infected.zip` (2598930264 bytes; partial=False)

## Inspected datasets

### Mushroom Image Dataset (Bangladesh, 2024)

- Status: **inspected**
- Raw archive: `D:\download\Mushroom Image Dataset (Bangladesh, 2024).zip`
- Size: 940534199 bytes
- Total files / images: 851 / 850
- Readable / corrupted images: 850 / 0
- Image formats: `{"JPEG": 850}`
- Class-folder labels: `{"Button Mushroom ": 91, "Golden Oyster Mushroom ": 66, "Oyster Mushroom ": 48, "White oyster ": 596, "Yellow Oyster Mushroom ": 49}`
- Class balance: `{"total_images": 850, "class_percentages": {"Button Mushroom ": 10.705882352941176, "Golden Oyster Mushroom ": 7.764705882352942, "Oyster Mushroom ": 5.647058823529412, "White oyster ": 70.11764705882354, "Yellow Oyster Mushroom ": 5.764705882352941}, "majority_to_minority_ratio": 12.416666666666666, "majority_class": "White oyster ", "minority_class": "Oyster Mushroom "}`
- Non-image file extensions: `{".jpeg": 2, ".jpg": 848, ".txt": 1}`
- Annotation formats: `{}`
- Annotation record counts: `{}`
- License evidence: `[]`

WARNING: folder labels contain leading/trailing whitespace: `{"Button Mushroom ": "Button Mushroom", "Golden Oyster Mushroom ": "Golden Oyster Mushroom", "Oyster Mushroom ": "Oyster Mushroom", "White oyster ": "White oyster", "Yellow Oyster Mushroom ": "Yellow Oyster Mushroom"}`. Preserve source labels, but normalize deliberately in any prepared copy.

#### Embedded metadata: `Mushroom Image Dataset (Bangladesh, 2024)/README.txt`

    Title
    Mushroom Image Dataset (Bangladesh, 2024)
    
    Summary
    A curated set of 1,860 high‑resolution greenhouse images of cultivated mushrooms collected at the Mushroom Development Institute, Savar (Dhaka), Bangladesh, during November–December 2024. Images are organized class‑wise into species‑specific folders to support computer‑vision research in species classification and downstream agricultural applications. No model training or algorithmic preprocessing is included.
    
    Classes (folders)
    - Button Mushroom (Agaricus bisporus)
    - Golden Oyster Mushroom (Pleurotus citrinopileatus)
    - Oyster Mushroom (Pleurotus spp.)
    - Pink Oyster Mushroom (Pleurotus djamor)
    - White oyster (Pleurotus ostreatus)
    - Yellow Oyster Mushroom (Pleurotus spp.)
    
    Folder layout
    /
    ├── Raw Images/
    │   ├── Button_Mushroom/
    │   ├── Golden_Oyster_Mushroom/
    │   ├── Oyster_Mushroom/
    │   ├── Pink_Oyster_Mushroom/
    │   ├── White_Oyster/
    │   └── Yellow_Oyster_Mushroom/
    └── README.md
    
    File naming
    - Raw: [ClassName]_[####].jpg  (e.g., White_Oyster_0001.jpg)
    - Labeled: [ClassName]_800_[####].jpg
    
    Collection protocol
    - Site: Mushroom Development Institute, Savar (Dhaka), Bangladesh
    - Period: Nov–Dec 2024
    - Environment: Controlled greenhouse; lighting varied (daylight, diffused, partial shade)
    - Views & distance: top/side/underside; approx. 20–90 cm
    - Verification: On‑site expert confirmation of species identity
    
    Equipment
    - Smartphones: Samsung S22, Redmi Note 11 Pro+
    - Notes: Default camera apps; no beautification/filters applied
    
    Image characteristics
    - Format: JPG
    - Resolution: 4512×6016 (raw), 800×800 (standardized)
    - Color space: sRGB (device default)
    - EXIF: Preserved in raw images where available
    
    Labels and splits
    - Labels are provided via species‑wise folders only in this release.
    - No edibility (Edible/Toxic) or quality (Fresh/Defective) annotations are included.
    - Suggested split: Train 70%, Validation 15%, Test 15% (stratified by species).
    
    Quality control
    - Manual inspection removed blurred, duplicate, or mislabelled images.
    - Standardized 800×800 copies generated without denoise/sharpen filters.
    - No synthetic augmentation provided.
    
    How to cite
    [Authors], Mushroom Image Dataset (Bangladesh, 2024). Mendeley Data, v1, DOI: [insert after publication]. URL: [dataset link].
    
    BibTeX (update after DOI is issued)
    @dataset{mushroom_bd_2024,
      author    = {Shayla Sharmin and Mahmudul Hasan and Md Zahid Hasan and Nafisa Tasneem Esha},
      title     = {Mushroom Image Dataset (Bangladesh, 2024)},
      year      = {2024},
      publisher = {Mendeley Data},
      doi       = {[DOI]},
      url       = {[Direct URL]}
    }
    
    Known limitations
    - Single‑site collection (Savar) may limit geographic diversity  
    - Class imbalance across species  
    - Real backgrounds may introduce visual noise for some tasks
    
    Planned updates
    - Optional edibility/quality splits as subfolders  
    - Metadata CSV (filename, species, capture notes)  
    - Official train/val/test CSV splits for reproducibility
    
    Contact
    - Corresponding author: Mahmudul Hasan, Daffodil International University  
    - Email: [[redacted email]]

#### Potential use (metadata-based; requires manual review)

- **DETECTION DATA:** no box annotations detected.
- **CLASSIFICATION DATA:** candidate if folder labels are image-level classes.
- **DISEASE/HEALTH DATA:** no disease/health class names detected.
- **CONTAMINATION DATA:** no contamination-specific class names detected.
- **HARD NEGATIVE DATA:** not established; every candidate negative requires manual review.
- **GENERALIZATION DATA:** possible external-domain evaluation after checking source, capture conditions, and duplicate leakage.
- **VALIDATION-ONLY DATA:** candidate for a separate external holdout; not farm validation.
- **NOT USEFUL / INCOMPATIBLE:** cannot be determined from metadata alone.
- **SEGMENTATION DATA:** no segmentation annotations detected.

Dimensions (top 20):

| Dimensions | Images |
|---|---:|
| 3000x4000 | 9 |
| 2592x4608 | 8 |
| 3468x4624 | 7 |
| 4624x3468 | 7 |
| 3072x4080 | 6 |
| 6144x8160 | 4 |
| 2198x1966 | 3 |
| 3165x3341 | 3 |
| 4000x3000 | 3 |
| 1099x1116 | 2 |
| 1693x1324 | 2 |
| 2279x2330 | 2 |
| 2502x2699 | 2 |
| 2519x2636 | 2 |
| 2705x2345 | 2 |
| 2926x3886 | 2 |
| 2940x2579 | 2 |
| 3026x2625 | 2 |
| 3100x3279 | 2 |
| 3179x3300 | 2 |

Duplicate summary: 17 extra exact duplicate image copies within this archive; 0 cross-project exact SHA-256 matches; 123 within-archive near-duplicate pairs by dHash (when analysis completed).
Full filename/hash matches and duplicate paths are in `duplicate_report.json`.
No dataset has been copied into `data/farm_validation/`.

### Mushroom Disease Dataset (Healthy, Single Infected

- Status: **inspected**
- Raw archive: `D:\download\Mushroom Disease Dataset (Healthy, Single Infected.zip`
- Size: 2598930264 bytes
- Total files / images: 762 / 761
- Readable / corrupted images: 761 / 0
- Image formats: `{"JPEG": 761}`
- Class-folder labels: `{"Healthy": 299, "Mixed_Infected": 315, "Single_Infected": 147}`
- Class balance: `{"total_images": 761, "class_percentages": {"Healthy": 39.2904073587385, "Mixed_Infected": 41.39290407358738, "Single_Infected": 19.316688567674113}, "majority_to_minority_ratio": 2.142857142857143, "majority_class": "Mixed_Infected", "minority_class": "Single_Infected"}`
- Non-image file extensions: `{".jpg": 761, ".txt": 1}`
- Annotation formats: `{}`
- Annotation record counts: `{}`
- License evidence: `["Mushroom Disease Dataset (Healthy, Single Infected/Mushroom Disease Dataset (Healthy, Single infected & Mixed infected )/metadata.txt"]`

#### Embedded metadata: `Mushroom Disease Dataset (Healthy, Single Infected/Mushroom Disease Dataset (Healthy, Single infected & Mixed infected )/metadata.txt`

    Dataset Name: Mushroom Disease Dataset (Healthy, Single Infected & Mixed Infected)
    Total Images: 761
    Image Format: jpg (originally captured in HEIC and converted to JPG)
    Image Resolution: 96 dpi (images were originally captured in HEIC at 72 dpi and converted to JPG at 96 dpi)
    Capture Device: iPhone 11 Pro Max
    Location: Mushroom Development Institute , Savar, Dhaka, Bangladesh.
    Capture Date Range: April 2025
    
    Conditions Covered:
        - Healthy mycelium growth
        - Single mold contamination (suspected Trichoderma, Aspergillus, or Rhizopus)
        - Mixed conditions (e.g., healthy + mold or mold + mold in the same image)
    
    Image Naming Convention:
        IMG_####.jpg (e.g., IMG_3107.jpg, IMG_3036 3.jpg)
    
    Annotation Status: Not annotated
    Recommended Use Cases:
        - Multi-label image classification
        - Fungal contamination detection
        - Dataset augmentation and transfer learning
        - Future labeling and segmentation tasks
        - Agricultural technology research
        - Supervised and unsupervised learning
        - Anomaly Detection
    
    Ethical Considerations:
        - No humans or private/confidential content present.
        - Images captured in a controlled, private environment with institutional consent.

#### Potential use (metadata-based; requires manual review)

- **DETECTION DATA:** no box annotations detected.
- **CLASSIFICATION DATA:** candidate if folder labels are image-level classes.
- **DISEASE/HEALTH DATA:** possible image-level disease labels; semantics need review.
- **CONTAMINATION DATA:** possible only if labels explicitly identify contamination and are visually verified.
- **HARD NEGATIVE DATA:** not established; every candidate negative requires manual review.
- **GENERALIZATION DATA:** possible external-domain evaluation after checking source, capture conditions, and duplicate leakage.
- **VALIDATION-ONLY DATA:** candidate for a separate external holdout; not farm validation.
- **NOT USEFUL / INCOMPATIBLE:** cannot be determined from metadata alone.
- **SEGMENTATION DATA:** no segmentation annotations detected.

Dimensions (top 20):

| Dimensions | Images |
|---|---:|
| 3024x4032 | 697 |
| 4032x3024 | 63 |
| 2466x4032 | 1 |

Duplicate summary: 35 extra exact duplicate image copies within this archive; 43 cross-project exact SHA-256 matches; 38 within-archive near-duplicate pairs by dHash (when analysis completed).
Full filename/hash matches and duplicate paths are in `duplicate_report.json`.
No dataset has been copied into `data/farm_validation/`.

## Existing local project datasets

### Annotated Oyster Mushroom source

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\oyster_source`
- Intended task: detection/growth research source
- Image count / formats: 25318 / `{".jpg": 25318}`
- Class folders: `{"Immature": 5124, "Mature": 3158, "Mushroom Images": 15926, "Raw Images": 1110}`
- Split class counts: `{}`
- Annotation sidecar counts: `{".json": 1665, ".txt": 1669, ".xml": 1667}`
- Dimensions/modes: `{"status": "not_fully_inspected_due_to_large_image_count", "image_count": 25318}`

### Prepared oyster mushroom YOLO

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\oyster_mushroom_yolo`
- Intended task: single-class mushroom detection
- Image count / formats: 555 / `{".jpg": 555}`
- Class folders: `{"images": 555}`
- Split class counts: `{}`
- Annotation sidecar counts: `{".txt": 555}`
- YOLO config: names=`{"0": "mushroom"}`, boxes=`{"mushroom": 8282}`, empty labels=0, invalid rows=0.
- Split validation: **issues_found**; errors=40, warnings=0, exact duplicate pairs=0, cross-split near-duplicate pairs=3784, source-group leakage=0.
- Dimensions/modes: `{"readable_images_inspected": 555, "counts": {"1920x1080": 555}, "modes": {"RGB": 555}}`

### Prepared maturity detection candidate

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\prepared\oyster_maturity_detection_v2`
- Intended task: mature/immature object detection
- Image count / formats: 555 / `{".jpg": 555}`
- Class folders: `{"images": 555}`
- Split class counts: `{}`
- Annotation sidecar counts: `{".json": 1, ".txt": 555}`
- YOLO config: names=`{"0": "mature", "1": "immature"}`, boxes=`{"immature": 5093, "mature": 3149}`, empty labels=0, invalid rows=0.
- Split validation: **passed**; errors=0, warnings=0, exact duplicate pairs=0, cross-split near-duplicate pairs=0, source-group leakage=0.
- Dimensions/modes: `{"readable_images_inspected": 555, "counts": {"1920x1080": 555}, "modes": {"RGB": 555}}`

### Superseded maturity detection candidate

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\prepared\oyster_maturity_detection`
- Intended task: invalid maturity split retained for audit
- Image count / formats: 555 / `{".jpg": 555}`
- Class folders: `{"images": 555}`
- Split class counts: `{}`
- Annotation sidecar counts: `{".json": 1, ".txt": 555}`
- Local metadata files:
  - `README.md`: # Superseded maturity candidate — do not train  This prepared dataset failed the current validator's near-duplicate leakage check. Its split was created with a difference hash that did not match the validator's average hash. It is retained for auditability and must not be used for training or evaluation.  Prepare a new version with `scripts/prepare_maturity_dataset.py` and require a clean result from `scripts/validate_training_dataset.py` before training.
- Dimensions/modes: `{"readable_images_inspected": 555, "counts": {"1920x1080": 555}, "modes": {"RGB": 555}}`

### External disease review-only preparation

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\prepared\mushroom_disease_healthy_single_infected\three_class_review_only`
- Intended task: three-label disease classification review
- Image count / formats: 683 / `{".jpg": 683}`
- Class folders: `{"Healthy": 268, "Mixed_Infected": 277, "Single_Infected": 138}`
- Split class counts: `{"test": {"Healthy": 40, "Mixed_Infected": 42, "Single_Infected": 21}, "train": {"Healthy": 188, "Mixed_Infected": 193, "Single_Infected": 96}, "val": {"Healthy": 40, "Mixed_Infected": 42, "Single_Infected": 21}}`
- Annotation sidecar counts: `{".json": 1}`
- Split validation: **passed**; errors=0, warnings=0, exact duplicate pairs=0, cross-split near-duplicate pairs=0, source-group leakage=0.
- Dimensions/modes: `{"readable_images_inspected": 683, "counts": {"3024x4032": 627, "4032x3024": 55, "2466x4032": 1}, "modes": {"RGB": 683}}`

### Existing Roboflow contamination

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\contamination_kaggle\raw\mushroom_contamination_detection.yolov8`
- Intended task: contamination object detection
- Image count / formats: 1566 / `{".jpg": 1566}`
- Class folders: `{"images": 1566}`
- Split class counts: `{"test": {"images": 73}, "train": {"images": 1348}, "valid": {"images": 145}}`
- Annotation sidecar counts: `{".txt": 1568}`
- YOLO config: names=`{"0": "contamination"}`, boxes=`{"contamination": 958}`, empty labels=665, invalid rows=0.
- Split validation: **issues_found**; errors=1, warnings=1, exact duplicate pairs=268, cross-split near-duplicate pairs=1342, source-group leakage=0.
- Local metadata files:
  - `README.dataset.txt`: # Mushroom Contamination Detection > 2026-04-10 5:01pm https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection  Provided by a Roboflow user License: CC BY 4.0
  - `README.roboflow.txt`: Mushroom Contamination Detection - v2 2026-04-10 5:01pm ==============================  This dataset was exported via roboflow.com on April 10, 2026 at 12:26 PM GMT  Roboflow is an end-to-end computer vision platform that helps you * collaborate with your team on computer vision projects * collect & organize images * understand and search unstructured image data * annotate, and create datasets * export, train, and deploy computer vision models * use active learning to improve your dataset over time  For state of the art Computer Vision training notebooks you can use with this dataset, visit https://github.com/roboflow/notebooks  To find over 100k other datasets and pre-trained models, visit https://universe.roboflow.com  The dataset includes 1566 images. Mushroom-Contamination-Detection are annotated in YOLOv8 format.  The following pre-processing was applied to each image: * Auto-orientation of pixel data (with EXIF-orientation stripping) * Resize to 640x640 (Stretch)  The following a
- Dimensions/modes: `{"readable_images_inspected": 1566, "counts": {"640x640": 1566}, "modes": {"RGB": 1566}}`

### Existing disease source

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\mushroom_disease_source`
- Intended task: health/disease classification source
- Image count / formats: 680 / `{".jpg": 680}`
- Class folders: `{"healthy": 299, "mixed_infected": 309, "single_black_mold": 12, "single_green_mold": 60}`
- Split class counts: `{}`
- Annotation sidecar counts: `{}`
- Dimensions/modes: `{"readable_images_inspected": 680, "counts": {"3024x4032": 617, "4032x3024": 63}, "modes": {"RGB": 680}}`

### Prepared disease classification

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\mushroom_disease_classification`
- Intended task: health/disease classification splits
- Image count / formats: 680 / `{".jpg": 680}`
- Class folders: `{"healthy": 299, "mixed_infected": 309, "single_black_mold": 12, "single_green_mold": 60}`
- Split class counts: `{"test": {"healthy": 30, "mixed_infected": 31, "single_black_mold": 1, "single_green_mold": 6}, "train": {"healthy": 209, "mixed_infected": 216, "single_black_mold": 9, "single_green_mold": 42}, "val": {"healthy": 60, "mixed_infected": 62, "single_black_mold": 2, "single_green_mold": 12}}`
- Annotation sidecar counts: `{}`
- Split validation: **issues_found**; errors=1, warnings=9, exact duplicate pairs=35, cross-split near-duplicate pairs=6, source-group leakage=0.
- Dimensions/modes: `{"readable_images_inspected": 680, "counts": {"3024x4032": 617, "4032x3024": 63}, "modes": {"RGB": 680}}`

### Existing Mendeley HEIC disease source

- Status: `present`
- Path: `D:\mushroom-farm-ai\data\mushroom_disease_mendeley`
- Intended task: original health/disease classification source
- Image count / formats: 680 / `{".heic": 680}`
- Class folders: `{"Mixed-infected": 309, "black mold": 12, "green mold": 60, "healthy": 299}`
- Split class counts: `{}`
- Annotation sidecar counts: `{".txt": 1}`
- Local metadata files:
  - `Mushroom Disease Dataset (Healthy, Black Mold & Gr\Mushroom Disease Dataset (Healthy, Black Mold & Green Mold)\metadata.txt.txt`: Dataset Name: Mushroom Disease Dataset (Healthy, Black Mold & Green Mold) Total Images: 680 Image Format: HEIC Image Resolution: 72 dpi Capture Device: iPhone 11 Pro Max Location: Mushroom Development Institute , Savar, Dhaka, Bangladesh. Capture Date Range: April 2025  Conditions Covered:     - Healthy mycelium growth     - Green mold contamination (suspected Trichoderma)     - Black mold contamination (suspected Aspergillus or Rhizopus)     - Mixed conditions (e.g., healthy + mold in the same image)  Image Naming Convention:     IMG_####.HEIC (IMG_3107.HEIC, IMG_3036 3.HEIC)   Annotation Status: Not annotated Recommended Use Cases:     - Multi-label image classification     - Fungal contamination detection     - Dataset augmentation and transfer learning     - Future labeling and segmentation projects     - Agricultural Technology     - Supervised Learning and Unsupervised Learning     - Anomaly Detection  Ethical Considerations:     - No humans or private/confidential content presen
- Decoder note: `{".heic": 680}`; these source files are not counted as corrupt.
- Dimensions/modes: `{"readable_images_inspected": 0, "counts": {}, "modes": {}}`

### Mushroom Roboflow staging

- Status: `present_empty`
- Path: `D:\mushroom-farm-ai\data\mushroom_roboflow`
- Intended task: Roboflow dataset staging
- Image count / formats: 0 / `{}`
- Class folders: `{}`
- Split class counts: `{}`
- Annotation sidecar counts: `{}`
- Dimensions/modes: `{"readable_images_inspected": 0, "counts": {}, "modes": {}}`
- No images are staged here; do not assume the referenced external dataset is present.

### Top-level Annotated Oyster Mushroom Images

- Status: `present_empty`
- Path: `D:\mushroom-farm-ai\Annotated Oyster Mushroom Images`
- Intended task: legacy location check
- Image count / formats: 0 / `{}`
- Class folders: `{}`
- Split class counts: `{}`
- Annotation sidecar counts: `{}`
- Dimensions/modes: `{"readable_images_inspected": 0, "counts": {}, "modes": {}}`
- No images are staged here; do not assume the referenced external dataset is present.

## Additional user-identified Roboflow sources

The entries below are leads supplied by the project owner, not datasets verified or downloaded by this inventory. Counts, classes, and licenses are owner-provided estimates until checked against the actual exports.
A public-page metadata attempt on 2026-09-30 returned HTTP 403 for the fruiting-bag, contamination-v3, oyster-test, and workspace pages. The immature/mature and mushroom-classification pages returned only the upload shell. No project metadata was independently confirmed.

- **Oyster Fruiting Bag Contamination Detection** — [https://universe.roboflow.com/oyster-mushroom-fruiting-bag/contamination-detection-ozkwx](https://universe.roboflow.com/oyster-mushroom-fruiting-bag/contamination-detection-ozkwx); intended use: contamination detection; current local export: not found; download status: not downloaded; metadata check: web fetch returned HTTP 403; metadata not independently verified.
- **Mushroom Contamination Detection v3** — [https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection/dataset/3](https://universe.roboflow.com/capstone-ewu/mushroom-contamination-detection/dataset/3); intended use: contamination detection; current local export: not found; download status: not downloaded; metadata check: web fetch returned HTTP 403; metadata not independently verified.
- **Oyster Test** — [https://universe.roboflow.com/oyster-mushroom-lqzgu/oyster-test](https://universe.roboflow.com/oyster-mushroom-lqzgu/oyster-test); intended use: maturity / quality detection; current local export: not found; download status: not downloaded; metadata check: web fetch returned HTTP 403; metadata not independently verified.
- **Oyster Immature/Mature** — [https://universe.roboflow.com/ros2-plan/oyster-mushroom-bkezg](https://universe.roboflow.com/ros2-plan/oyster-mushroom-bkezg); intended use: growth-stage detection; current local export: not found; download status: not downloaded; metadata check: web fetch returned only the upload shell; metadata not independently verified.
- **Mushroom Classification** — [https://universe.roboflow.com/mushroom-01i2l/mushroom-1gbeb](https://universe.roboflow.com/mushroom-01i2l/mushroom-1gbeb); intended use: species/category classification; current local export: not found; download status: not downloaded; metadata check: web fetch returned only the upload shell; metadata not independently verified.
- **Oyster Mushroom Workspace** — [https://universe.roboflow.com/oyster-mushroom-lqzgu](https://universe.roboflow.com/oyster-mushroom-lqzgu); intended use: multiple candidate projects; inspect before selection; current local export: not found; download status: not downloaded; metadata check: web fetch returned HTTP 403; metadata not independently verified.

## Model and split safety

Keep detector, general classification, disease/health, contamination, and farm-validation
data separate. Do not create random image-level splits when capture/session/bag/source
metadata indicates related images; use group-aware splits and keep the external test set
untouched until model selection is complete. This inspection does not initiate training.

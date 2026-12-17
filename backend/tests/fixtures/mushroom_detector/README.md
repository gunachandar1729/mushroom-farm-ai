# Oyster mushroom detector evaluation fixture

This is a new evaluation fixture, not the unrecovered historical 847x705
regression image.

- Image: `1673734178838.jpg`
- Dimensions: 1920x1080
- YOLO label file: `1673734178838.txt`
- Ground-truth boxes: 22 mushroom-cluster boxes
- Source: local held-out oyster mushroom YOLO dataset at
  `data/oyster_mushroom_yolo/images/test/1673734178838.jpg` and its paired
  `labels/test/1673734178838.txt`; both fixture files are byte-for-byte copies.
- SHA-256: `97d7a0e1ef04b9d0e8ca5df6680e6c25a832191e055029513d8c287e12f6adfc`

The image shows rows of grow bags and fruiting oyster clusters under grayscale
night-vision/low-light conditions. It is useful for detector diagnostics in a
farm-like scene, but it is not confirmed to be from the user's farm or to match
the historical demo image. All 22 source Pascal VOC annotations are marked
`difficult=1`; they identify cluster-sized regions rather than individual caps.
Consequently, a prediction need not correspond one-to-one with every labeled
box, and metrics must be interpreted as an evaluation signal rather than
biological ground truth.

With the current local checkpoints, the evaluator produced 61 post-NMS
predictions from 154 support-agreed candidates. At IoU 0.50, 13 were matched
true positives, 48 were false positives, and 9 labels were unmatched
(precision 0.213, recall 0.591, F1 0.313, matched-box average IoU 0.690). At
IoU 0.30, the counts were 17 true positives, 44 false positives, and 5 false
negatives (precision 0.279, recall 0.773, F1 0.410).

The 206 primary raw detection scores ranged from 0.2009 to 0.9417 (median
0.4655, 90th percentile 0.8143); the 146 support scores ranged from 0.2001 to
0.9016 (median 0.4055, 90th percentile 0.7387). Final current-strategy scores
ranged from 0.2001 to 0.9016 (median 0.4360, 90th percentile 0.7936). These
are model confidence outputs, not calibrated probabilities.

The diagnostic one-to-one support matcher accepted 118 primary/support pairs
instead of 154. After NMS it left 60 predictions; at IoU 0.50, it had 12 true
positives, 48 false positives, and 10 false negatives (precision 0.200, recall
0.545, F1 0.293). On this fixture that alternative slightly reduced recall and
did not improve precision, so it remains diagnostic and is not deployed.

The current NMS removed 93 candidates; the alternative removed 58. No scene
object boxes filtered this image. NMS duplicate removals are recorded in
`runs/mushroom_fixture_evaluation.json`. Some boxes remain poorly localized or
unmatched even after NMS, so duplicate suppression is only part of the
61-detection problem. Since the annotations are difficult cluster-level labels,
the unmatched predictions are false positives relative to these labels, not
proof that each is a biological false positive.

Do not assert an exact prediction count. Run the offline diagnostic evaluator:

```powershell
py scripts/evaluate_mushroom_detector.py `
  --image backend/tests/fixtures/mushroom_detector/1673734178838.jpg `
  --labels backend/tests/fixtures/mushroom_detector/1673734178838.txt `
  --output runs/mushroom_fixture_evaluation.json
```

The JSON report includes crop provenance, primary/support detections, current
reusable-support matching, a diagnostic one-to-one alternative, global NMS
removals, scene-object filtering, and precision/recall/F1 at IoU 0.30 and 0.50.
It does not modify production inference or expose these details in the dashboard.

Global NMS uses confidence-descending greedy selection at IoU 0.35, comparing
all boxes after crop offsets have been added back into full-image coordinates.
The detector is currently single-class, so NMS does not use class IDs. NMS can
suppress a nearby true cluster only when its box overlaps a higher-confidence
box at or above that IoU; deterministic unit cases cover duplicate, adjacent,
cross-crop, and separate boxes.

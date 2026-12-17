# MycoField final submission and presentation checklist

**Current scope:** mushroom and contamination detection, manual annotation of
our own dataset, and the ESP32-CAM + DHT22 + Supabase farm setup. Growth
measurement is out of scope. This checklist is based on the checked-in code and
reports plus the hardware/deployment facts confirmed by the project team.

## Must complete before presenting

1. **Freeze and explain the scope.** Use one title and objective throughout:
   “Mushroom and contamination detection with manually curated dataset
   annotations, integrated with ESP32-CAM/DHT22 farm monitoring and Supabase
   storage.” Remove growth measurement from current objectives and results.
2. **Confirm the live model.** On the presentation laptop, record the exact
   checkpoint file used by the demo, its class names, confidence threshold,
   input image size, and whether it is mushroom detection or contamination
   detection. Run at least one known image and save the unedited input,
   prediction, and annotated output. Do not substitute the not-promoted
   candidate without a separate validation decision.
3. **Reconcile the dataset counts before putting them on a slide.** Existing
   project artifacts disagree: one report records the V3 source as 1,742
   images/1,067 boxes, while the local dataset-library record previously
   displayed 1,742 images/1,069 annotations. Another clean candidate contains
   742 labeled images/786 boxes. Choose the exact dataset/version used in the
   demo and quote counts from its matching final report only. Do not combine
   these totals.
4. **Explain labels honestly.** The local V3 dataset is one class,
   `contamination`; mushroom boxes are a separate task/dataset. Classification
   labels are not bounding boxes. “No contamination” in the annotator means a
   manually reviewed image with an empty YOLO label; it is not a detection
   class. The 665 empty-label images in the clean contamination report are
   recorded as unknown, not confirmed negatives.
5. **Show annotation provenance.** Prepare one example of a manually drawn or
   corrected box, one example of a reviewed empty-label image if available,
   the class selector, and the export/validation result. Do not show an
   unreviewed image as ground truth.
6. **Verify the hardware/data flow using the actual deployment.** Prepare a
   photo or short video of the ESP32-CAM and DHT22, a wiring/pin diagram, a
   current capture/temperature/humidity example, and a redacted view of the
   Supabase record/image storage. Explain that device firmware/write code is
   not in this repository; supply the actual firmware source separately if
   required by the submission.
7. **Present model metrics with the caveat.** The documented clean
   contamination candidate was trained for 10 epochs and not promoted. Its
   dataset-test metrics (precision 0.8867, recall 0.8270, F1 0.8558, mAP50
   0.8771, mAP50-95 0.6590) are against the supplied annotations, not verified
   farm truth. 107/111 test images overlapped the older production
   checkpoint's training data; independent production comparison, verified
   negative performance, annotation semantic quality, and farm accuracy are
   **NOT MEASURED**. Prefer not to lead with these metrics; if shown, display
   the caveat beside them.
8. **Test the demo path once end-to-end.** Start the API, open `/`, open
   `/annotator`, load the chosen dataset/image, run the chosen detection,
   manually review a box, validate/export if those are in the presentation,
   and confirm Supabase-backed farm data appears. Keep a short local recording
   and screenshots as a fallback. Never expose `.env`, keys, private URLs, or
   personal data.
9. **Backend tests.** From the project root, run:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest backend\tests -q
   ```

   Latest run after the documentation updates: **94 passed, 1 warning** in
   69.02 seconds. The warning is a Pydantic v2 deprecation in
   `backend/app/core/config.py`; it did not fail tests. Flutter testing is not
   verified; its current generated widget test refers to an obsolete app class.
10. **Package the actual deliverables.** The Review-2 report is available as
    `docs/report/MycoField_Review_2.docx`, `MycoField_Review_2.pdf`, and its
    HTML source. Complete the intentionally blank cover details, replace its
    screenshot placeholders with real application evidence, and verify the
    dataset/model facts before submission. Also save the final slide deck,
    source/version snapshot, dataset summary, model evaluation and limitations,
    hardware evidence, and demo screenshots/video in the university-required
    location. The `docs/paper/` and `docs/ppt/` folders do not contain verified
    final deliverables.

## Presentation structure (recommended)

1. Problem and motivation: contamination can harm mushroom cultivation and
   image inspection is repetitive.
2. Objective and scope: detect mushrooms/contamination and build a reliable,
   manually reviewed dataset; state that growth measurement is not included.
3. System architecture: ESP32-CAM + DHT22 → Supabase farm records/images →
   FastAPI/dashboard; separate local annotation and model-training workflow.
4. Dataset: sources, selected version, exact image/box/class counts, split
   method, duplicate checks, and how negatives are defined.
5. Method: YOLO model/checkpoint and inference pipeline; manual box annotation,
   validation, and YOLO export.
6. Demonstration: show a farm image, prediction, and annotator workflow.
7. Results: only the metrics for the exact model/dataset actually used, with
   test limitations visible.
8. Limitations and next steps: firmware source is outside this repo; resolve
   dataset count/label questions, add verified clean negatives, manually audit
   box semantics, create independent farm validation, then retrain/evaluate.

## Suggested short explanation

“MycoField focuses on mushroom and contamination detection. Our farm setup uses
an ESP32-CAM and DHT22, with Supabase storing the farm images and records. We
use YOLO-based detection and built a manual annotation workspace so we can
review and create our own bounding boxes instead of inventing labels from
classification folders. We validate the dataset before exporting it for
training. The current limitation is that our contamination candidate does not
yet have an independent, verified farm evaluation, so its dataset metrics are
not presented as real-world accuracy.”

## Do not claim

- That growth measurement is a current deliverable.
- That the clean candidate is the production model or was approved for
  deployment.
- That the candidate metrics prove farm accuracy.
- That empty, unreviewed labels are confirmed clean/negative examples.
- That the ESP32-CAM/DHT22 firmware is included in this repository.
- That the external disease/species datasets have been automatically mapped to
  the contamination classes.
- That Firebase push notifications are delivered.

See `data/reports/contamination_candidate_comparison.md`,
`data/reports/contamination_clean_dataset.md`, `docs/DATASETS.md`, and
`docs/EVALUATION.md` for the evidence behind these boundaries.

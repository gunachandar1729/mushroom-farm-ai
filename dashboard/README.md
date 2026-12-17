# Web dashboard and manual dataset annotator

The browser app is `templates/index.html` (HTML, CSS, and JavaScript in one
file), served by `backend/app/api/dashboard.py`.

- `/` — farm dashboard for ESP32-CAM/DHT22/Supabase farm records in the
  deployed setup.
- `/annotator` — separate manual dataset workspace.
- `/static/mycofield-icon.svg` — web icon.

The project's farm setup uses Supabase for records and image storage; dashboard
REST reads are present in this repository. The device firmware/write path lives
outside the checked-in `firmware/` folder and should be demonstrated from the
actual deployed setup. Do not expose credentials.

## Image screening

The dashboard's uploaded-image contamination result is conservative: signals
below 50% confidence are shown as **Needs review**, not as a confirmed
detection. Only results at or above 50% are labeled detected and drawn as
contamination boxes. A low-confidence result is not proof of contamination,
and “Not detected” does not establish that an image is contamination-free.
When a manual upload exactly matches a confirmed image in the Annotation Studio,
its saved boxes are overlaid separately in cyan and identified as manual labels;
they are not AI predictions and are never used to change the model output.

## Annotation workspace

The annotator supports ZIP inspection before import, individual image uploads,
manual YOLO boxes, classes, annotation history, explicit dataset splits,
validation, and YOLO export. Working annotations are stored locally under
`data/dataset_manager/`; this is separate from the project's Supabase farm
image/record storage. Source classification labels are not converted to
bounding boxes. “No contamination” means a reviewer saves the image with an
empty label; it is not a detection class. The selector also offers existing
detection classes and a shortcut to add a custom class.

Growth-analysis screens/routes that remain from earlier prototypes are outside
the current submission scope. Do not present growth measurement as a current
project capability.

Run the backend from the project root and visit `http://127.0.0.1:8000/` or
`http://127.0.0.1:8000/annotator`. Follow
`docs/SUBMISSION_CHECKLIST.md` for tomorrow's presentation preparation.

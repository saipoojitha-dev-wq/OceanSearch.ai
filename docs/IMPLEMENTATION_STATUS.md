# OceanSearch.ai — Implementation Status

**Last updated:** 2026-12-21 — marine recognition engine upgrade

---

## Phase 1: Project Inspection & Model Verification — COMPLETED
- Verified `.venv` (Python 3.11.18), models (`mbari_315k_yolov8.pt`, `marine_detection_v1.pt`), datasets, and scripts preserved untouched.
- Installed backend packages into `.venv` (`fastapi`, `uvicorn[standard]`, `python-multipart`, `httpx`, `google-genai`, `reportlab`, `lap`, `python-dotenv`, `pytest`).
- Verified WoRMS REST API, OBIS v3 API, Wikipedia REST API, ByteTrack tracking, and OpenCV video codecs.

## Phase 2: Backend & Real Image Inference — COMPLETED

### Completed Work
- Implemented SQLite schema & `OceanRepository` (`backend/database/db.py`, `repository.py`) covering `analyses`, `video_jobs`, `journal_entries`, and `api_cache`.
- Implemented documented Pydantic schemas (`backend/schemas/{common,analysis,species,journal,chat}.py`).
- Implemented `FileManager` (`backend/services/file_manager.py`) with extension/Pillow image verification, path-traversal protection, and video container/duration validation.
- Implemented `TaxonomyMapper` (`backend/services/taxonomy_mapper.py`) preserving exact taxonomic ranks (`species`, `genus`, `family`, `class`, `order`, `phylum`, `species_complex`, `non_organism_or_part`) without fabricating species identifications.
- Implemented `ModelManager` (`backend/services/model_manager.py`) with lazy loading, CPU-first inference, dynamic label reading, and single-active-model memory hygiene.
- Implemented `image_enhancer.py` (OpenCV CLAHE + bounded underwater red/color compensation with non-evidence disclaimer) and `ImageAnalyzerService` (`backend/services/image_analyzer.py`).
- Implemented FastAPI app (`backend/main.py`) with CORS, `/storage` static media mount, `/api/health`, `/api/models`, `/api/models/{model_id}/labels`, `/api/analyze/image`, and `/api/analyses/{analysis_id}`.

### Files Created in Phase 2
- `backend/database/db.py`
- `backend/database/repository.py`
- `backend/schemas/__init__.py`, `common.py`, `analysis.py`, `species.py`, `journal.py`, `chat.py`
- `backend/services/__init__.py`, `container.py`, `file_manager.py`, `taxonomy_mapper.py`, `model_manager.py`, `image_enhancer.py`, `image_analyzer.py`
- `backend/api/__init__.py`, `routes_health.py`, `routes_models.py`, `routes_analysis.py`
- `backend/main.py`
- `frontend/package.json` (prepared for Phase 3)

### Tests Performed in Phase 2
- FastAPI `TestClient` tests against `/api/health`, `/api/models`, and `/api/analyze/image`:
  - `mbari_315k_yolov8` on `datasets/raw/octopus_sample.png` with CLAHE enhancement: 7 real detections (`Enteroctopus dofleini` 88.3%, `Embassichthys bathybius` 77.7%, `Sebastolobus` genus 63.5%, `Microstomus pacificus` 53.3%, `Strongylocentrotus fragilis` x2, `Ophiuroidea` class 30.4%) in ~3.07s on CPU.
  - `marine_detection_v1` on `datasets/raw/octopus_sample.png`: 1 detection (`Sea Urchin` / `Strongylocentrotus fragilis` 32.8%) in ~0.85s on CPU.

## Phase 3: Frontend Foundation — COMPLETED
- React/Vite/Tailwind/Leaflet/Framer Motion dependencies are installed and configured.
- Built the shared navigation, footer, underwater backdrop, cinematic Home page, About/model-transparency page, and route shells for all major features.

## Phases 4–10: Full Feature Implementation — COMPLETED
- Photo Explorer: upload validation, model selection, confidence controls, CLAHE/color correction, original/annotated/enhanced media views, and journal archival.
- Video Explorer: asynchronous ByteTrack jobs, progress/cancellation, observation timelines, snapshots, and journal archival.
- Encyclopedia + Ocean Atlas: WoRMS search/details, conservation metadata, IUCN/FishBase integration hooks, OBIS occurrence records, filtering, and Leaflet cluster maps.
- Digital Marine Field Journal: persistent SQLite CRUD, search/filtering, bookmarks, editing/deletion, PDF dossiers, and CSV exports.
- Marine AI Assistant: grounded local deterministic responses and Gemini mode with explicit media-upload consent.
- Setup and launch automation: `setup.ps1`, `start.ps1`, environment templates, and model/storage verification.
- Documentation: project architecture, launch instructions, API documentation, model limitations, and scientific caveats are included in `README.md`.

## Verification Completed
- Backend test suite: `10 passed`.
- Frontend production build: successful Vite build.
- Live backend smoke check: `/api/health` returned `status: ok` with CPU device and both model weights available.
- Live frontend smoke check: Vite served the application at `http://127.0.0.1:5173/` with HTTP 200.

## Marine Recognition Engine Upgrade — Implemented, Evaluation Incomplete

### Changes
- Preserved the existing MBARI YOLOv8 and custom YOLO11 weights and IDs; added official Ultralytics YOLOv8s-World v2 as the default general marine detector. Its ~24.7 MiB weight is downloaded into `models/` only on first use.
- Configured the requested 17 marine categories. Added Automatic Marine Discovery, General Marine Animals, Deep-Sea Exploration, and Custom Research Model choices to Photo Explorer and Video Explorer.
- Automatic Marine Discovery and General Marine Animals currently use the same YOLO-World detector and vocabulary. Cross-model automatic routing is intentionally disabled until representative validation is available; model scores are never compared across models.
- Added optional, lazy BioCLIP species refinement for Photo Explorer. The local candidate list is category-specific and non-exhaustive. Low or closely competing BioCLIP similarities abstain and retain the broader detector category.
- Overlapping, high-IoU detections with different labels are now both marked uncertain in photo and video output. No winner is selected from their scores.
- Kept existing database schema and datasets unchanged. Existing MBARI and custom model identifiers remain supported.

### Actual Checks and Results
- `python -m pytest backend\\tests -q`: **16 passed** (including current model/schema compatibility, uncertainty, and BioCLIP abstention tests).
- `npm run build`: successful Vite production build. The existing bundle-size warning remains.
- `python -m compileall -q backend`: successful.
- YOLO-World loaded on CPU and exposed all 17 configured classes. On the user-supplied turtle screenshot it predicted overlapping `Whale` (56.6%) and `Sea turtle` (43.6%) boxes. The API now flags both as uncertain and records that neither category was selected.
- BioCLIP ran locally on the supplied screenshot. Its top two sea-turtle candidates were `Caretta caretta` (0.3180) and `Chelonia mydas` (0.3174); the 0.0006 margin is below the abstention threshold, so no species name was returned.
- On the available deep-sea octopus sample YOLO-World returned `Fish` (51.6%), a miss. On available pilot sole/urchin samples it returned only `Fish` labels. It returned no marine detections for the Ultralytics bus and person test images.

### Known Limitations / Pending Evaluation
- The workspace does not contain independent turtle, shark, dolphin, jellyfish, and tropical-fish evaluation images. The turtle check above uses the supplied example, and the local pilot samples are not a representative held-out benchmark. Wikimedia Commons image retrieval was rate-limited during evaluation, so those requested categories remain untested.
- Consequently, these checks do **not** establish model accuracy or justify automatic routing. YOLO-World may miss deep-sea organisms or produce competing broad categories. Confidence values are model scores, not calibrated probabilities.
- BioCLIP's species candidates are limited and not exhaustive; its scores are used only for within-class abstention, never to choose between detection models. It is currently available for photo crops, not sampled video frames.
- CPU inference is supported; Intel UHD Graphics does not provide CUDA acceleration here. YOLO-World's ~24.7 MiB weight and optional BioCLIP weights consume additional disk/RAM when enabled.

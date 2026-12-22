# OceanSearch.ai — An Intelligent Marine Life Exploration and Discovery Platform

**Tagline:** *Explore the world beneath.*

OceanSearch.ai is a full-stack marine life computer vision, biodiversity atlas, and digital natural-history field journal platform built for real local execution on standard CPU hardware.

---

## 1. Problem Statement & Objectives

Underwater imagery captured by ROVs, divers, and autonomous survey cameras presents severe optical challenges: blue-green attenuation, marine snow, low contrast, and organisms frequently identifiable only to a genus, family, or broader taxonomic rank. Conventional object-detection demos ignore taxonomic uncertainty, conflate per-frame counts with true animal abundance, or fabricate ecological claims.

**Objectives:**
- Analyze underwater photographs and videos locally on CPU (with optional CUDA) using real marine detection models.
- Preserve honest taxonomic precision (species vs. genus, family, class, or non-organism class) and flag low-confidence detections as uncertain.
- Track moving organisms across video frames using ByteTrack and extract jumpable observation timelines.
- Ground species dossiers and interactive world distribution maps in authoritative scientific registries (WoRMS, OBIS, FishBase references, and optional IUCN Red List v4).
- Archive verified discoveries in a persistent local SQLite Digital Marine Field Journal with PDF and CSV report exports.
- Provide a grounded Marine AI Assistant supporting both Google Gemini (with explicit media-upload consent) and an offline deterministic local query mode.

---

## 2. Features

- **Photo Explorer:** Drag-and-drop JPG/PNG upload, four marine-recognition modes, optional local BioCLIP species refinement, configurable confidence threshold, optional OpenCV CLAHE underwater enhancement (with non-evidence disclaimer), interactive Original/Annotated/Enhanced comparison slider, downloadable annotated PNG, and one-click archival to Field Journal.
- **Video Explorer:** Asynchronous background video analysis (no backend blocking), progress reporting and cancellation, configurable sampling interval & duration caps, ByteTrack multi-object tracking distinguishing per-frame hits from estimated tracks, extracted observation snapshots, annotated video export (when local codecs support it), and clickable expedition timeline seeking.
- **Marine Encyclopedia:** Search WoRMS by common or scientific name, inspect hierarchical taxonomic lineage, ecological habitat & bathymetry notes, IUCN conservation status (when `IUCN_API_TOKEN` is configured), licensed imagery with attribution, and retrieval timestamps.
- **Ocean Atlas:** Interactive dark-ocean Leaflet world map with `leaflet.markercluster`, historical OBIS v3 occurrence plotting, invalid-coordinate filtering (`(0,0)` and out-of-range exclusion), date/depth filters, zoom-to-extent, and clear scientific distinction between historical occurrences and user photo capture locations.
- **Digital Marine Field Journal:** Naturalist parchment folio interface backed by SQLite (`storage/oceansearch.db`), search & species/date/bookmark filtering, editing, confirmation-protected deletion, PDF observation dossiers (`reportlab`), and UTF-8 CSV exports.
- **Marine AI Assistant:** Gemini can answer general-knowledge questions while keeping image/video claims grounded in detection counts, exact timestamps, and retrieved WoRMS/OBIS records; explicit consent is required before sending media pixels to Gemini. Without an API key, it uses local deterministic marine-observation queries.

---

## 3. Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite, Tailwind CSS, Framer Motion, Lucide React, React Router, Leaflet, React Leaflet, `leaflet.markercluster` |
| **Backend** | Python 3.11, FastAPI, Uvicorn, Pydantic, HTTPX, ReportLab |
| **AI & Vision** | Ultralytics YOLO (`YOLOv8` & `YOLO11n`), PyTorch (CPU default), ByteTrack (`lap`), OpenCV (CLAHE & video processing), Pillow |
| **Generative AI** | Official Google Gen AI SDK (`google-genai`) + Local deterministic fallback |
| **Database & Cache** | SQLite (`storage/oceansearch.db`) with repository layer (`analyses`, `video_jobs`, `journal_entries`, `api_cache`) |
| **Scientific Registries** | WoRMS REST API, OBIS v3 API, FishBase/SeaLifeBase references, Wikipedia/Wikimedia Commons REST API, optional IUCN Red List API v4 |

---

## 4. System Architecture

```text
+-------------------------------------------------------------------------+
|                    React + Vite Frontend (:5173)                        |
|  Home | Photo Explorer | Video Explorer | Encyclopedia | Atlas | Journal |
+-----------------------------------+-------------------------------------+
                                    | REST + Multipart + /storage media
                                    v
+-------------------------------------------------------------------------+
|                       FastAPI Backend (:8000)                           |
|  routes_health | routes_models | routes_analysis | routes_species       |
|  routes_distribution | routes_chat | routes_journal                     |
+---+---------------+-------------------+------------------+--------------+
    |               |                   |                  |
    v               v                   v                  v
ModelManager   VideoAnalyzer       Species/Atlas      Assistant & Reports
(Lazy CPU      (Background Thread  (WoRMS + OBIS +    (Gemini GenAI SDK or
 YOLO-World,    + ByteTrack)        IUCN + SQLite      Local Query Mode;
 MBARI, YOLO11)                    api_cache)         ReportLab PDF/CSV)
    |               |                   |                  |
    v               v                   v                  v
+-------------------------------------------------------------------------+
|      Local SQLite (storage/oceansearch.db) & Controlled Media Store     |
|        storage/{uploads, annotated, snapshots, reports, .ultralytics}   |
+-------------------------------------------------------------------------+
```

---

## 5. AI Models & Marine Recognition Modes

Photo Explorer and Video Explorer expose four modes:

| Mode | Model | Use |
| --- | --- | --- |
| **Automatic Marine Discovery** (default) | Ultralytics YOLOv8s-World v2 | General underwater photos using a fixed marine vocabulary |
| **General Marine Animals** | Same YOLO-World weights and vocabulary | Explicit general-marine detection |
| **Deep-Sea Exploration** | Existing MBARI YOLOv8 | Deep-sea and ROV imagery; 499 trained classes |
| **Custom Research Model** | Existing YOLO11n pilot | Experimental `Deepsea Sole` and `Sea Urchin` classes only |

The YOLO-World vocabulary includes sea turtle, shark, dolphin, whale, fish, seahorse,
octopus, squid, jellyfish, stingray, crab, lobster, shrimp, starfish, sea urchin, eel,
and coral. Its official Ultralytics weight (`models/yolov8s-worldv2.pt`) downloads on
first use. Both general modes currently use this same detector; cross-model automatic
routing is deliberately disabled until representative evaluation supports it.

An optional Photo Explorer BioCLIP control classifies detected animal crops against a
limited, category-specific candidate list. BioCLIP is loaded only when selected, runs
locally on CPU, and may abstain and retain the broader detector label. Its candidates
are not exhaustive, so even a proposed species needs visual verification. No paid API
or API key is required.

All model weights load lazily. The detector manager keeps only one active YOLO model;
the optional BioCLIP encoder loads separately only after opt-in. Intel UHD Graphics is
not a CUDA device, so the configured CPU path is used on such laptops.

### How to Add Species or Replace a Model
1. Prepare verified annotations (see `scripts/download_dataset.py` and `scripts/prepare_dataset.py`) and train your YOLO weights with Ultralytics.
2. Place the `.pt` weight file inside `models/` (never commit `.pt` weights to Git).
3. Register the new `ModelSpec` in `backend/services/model_manager.py` and optionally add taxonomic rank/common-name mappings in `backend/services/taxonomy_mapper.py`.
4. Model labels or configured open-vocabulary prompts are exposed on `/api/models/{model_id}/labels`.

---

## 6. Installation & Local Launch

### Automated Setup (Windows PowerShell)
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
This script verifies `.venv` (Python 3.11) and existing model weights, creates `storage/` subdirectories, installs missing Python & Node dependencies, initializes `.env` from `.env.example`, initializes SQLite, and reports optional credential status. YOLO-World weights download only when the mode is first run; BioCLIP weights download only when species refinement is enabled.

### Automated Launch
```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

### Manual Launch (Two Terminals)
1. **Backend:**
   ```powershell
   $env:YOLO_CONFIG_DIR = "C:\Users\DELL\Desktop\OceanSearch.ai\storage\.ultralytics"
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend:**
   ```powershell
   cd frontend
   npm run dev
   ```

### Local Addresses
- **Frontend:** `http://localhost:5173`
- **Backend API:** `http://localhost:8000`
- **Interactive Swagger Docs:** `http://localhost:8000/docs`

---

## 7. Environment Variable Configuration

Copy `.env.example` to `.env` (never commit `.env`):
- `GEMINI_API_KEY`: Optional Google Gemini API key. Leave blank to use the offline non-generative local assistant.
- `GEMINI_MODEL`: Supported Gemini model ID (default `gemini-2.5-flash`).
- BioCLIP and YOLO-World run locally without credentials; their pretrained weights are downloaded on first use.
- `IUCN_API_TOKEN`: Optional IUCN Red List API v4 Bearer token.
- `YOLO_DEVICE`: `cpu` by default (`cuda` used only if explicitly configured and available).
- `MAX_UPLOAD_IMAGE_MB`, `MAX_UPLOAD_VIDEO_MB`, `MAX_VIDEO_DURATION_SECONDS`: Configurable local resource safeguards.
- `VITE_API_BASE_URL`: Backend URL for the Vite client (`http://localhost:8000`).

---

## 8. Key API Endpoints

- `GET /api/health` — System diagnostics, device, model availability, capability flags.
- `GET /api/models` & `GET /api/models/{model_id}/labels` — Model metadata and dynamic label browser.
- `POST /api/analyze/image` — Underwater photograph analysis + optional CLAHE enhancement.
- `POST /api/analyze/video` — Asynchronous video detection + ByteTrack tracking job.
- `GET /api/jobs/{job_id}` & `POST /api/jobs/{job_id}/cancel` — Video job progress and cancellation.
- `GET /api/species/search` & `GET /api/species/{taxon_id}` — WoRMS + OBIS + FishBase/Wikimedia + IUCN dossier.
- `GET /api/distribution/{taxon_id}` — Validated historical OBIS occurrence coordinates.
- `POST /api/chat` — Marine assistant with Gemini general Q&A and grounded observation answers, or local marine query mode.
- `GET / POST /api/journal`, `GET / PUT / DELETE /api/journal/{entry_id}` — Persistent Field Journal CRUD.
- `GET /api/journal/{entry_id}/report` & `GET /api/journal/{entry_id}/csv` — PDF & CSV observation exports.

---

## 9. Known Limitations & Future Improvements

- **CPU Inference Speed:** Video tracking on CPU runs via configurable frame sampling rather than real-time 30 fps decoding.
- **YOLO-World Validation:** Marine categories are open-vocabulary prompts, not a marine-specialist accuracy guarantee. Automatic cross-model routing remains disabled until independent, representative images are evaluated. A high detector score is not a calibrated probability.
- **BioCLIP Candidate Scope:** Optional species refinement uses a limited candidate list and abstains on weak or closely competing matches. It is currently available for photo crops, not video frames.
- **ByteTrack Occlusion:** Estimated track IDs can split or merge when organisms leave frame or camera orientation shifts rapidly; track counts are never true population censuses.
- **API Credentials & External Catalogs:** IUCN Red List v4 requires an authorized token; FishBase web pages use Cloudflare protection so ecological citations link directly to FishBase/SeaLifeBase while open metadata comes from WoRMS, OBIS, and Wikimedia Commons.
- **Future Work:** Optional local ONNX/OpenVINO acceleration for Intel CPUs, expanded benthic species fine-tuning via FathomNet, and offline regional OBIS tile packs.

---

## 10. Credits & Licensing

- **MBARI & FathomNet:** `MBARI-315k-yolov8` pretrained model and FathomNet pilot imagery.
- **WoRMS & OBIS:** World Register of Marine Species (`marinespecies.org`) and Ocean Biodiversity Information System (`obis.org`).
- **Ultralytics, OpenCV, FastAPI, React, Leaflet:** Respect each dependency's open-source license (note Ultralytics AGPL-3.0 / enterprise licensing terms for production redistribution).

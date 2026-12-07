# UltraSound Analyzer

> **Status:** MVP v0 implemented (batch upload → analysis → report → sign-off)
> **Disclaimer:** This project is intended as **clinical decision-support software**, not an autonomous diagnostic device. It is **not** cleared or approved by any regulatory body (FDA, CE/MDR, etc.) and must not be used for diagnosis or treatment decisions until it has been validated and appropriately cleared. Every finding must be reviewed and signed off by a qualified clinician.

---

## Table of Contents

- [Vision](#vision)
- [MVP Strategy: Batch First, Stream Later](#mvp-strategy-batch-first-stream-later)
- [Problem Statement](#problem-statement)
- [Goals and Non-Goals](#goals-and-non-goals)
- [Key Features](#key-features)
- [How It Works (Conceptual Flow)](#how-it-works-conceptual-flow)
- [System Architecture](#system-architecture)
- [Technical Stack](#technical-stack)
- [Data, Privacy, and Compliance](#data-privacy-and-compliance)
- [Repository Structure](#repository-structure)
- [Detailed Project Plan](#detailed-project-plan)
- [Milestones and Timeline](#milestones-and-timeline)
- [Definition of Done](#definition-of-done)
- [Success Metrics](#success-metrics)
- [Risks and Mitigations](#risks-and-mitigations)
- [Roadmap: Batch → Stream](#roadmap-batch--stream)
- [Open Questions](#open-questions)
- [Getting Started](#getting-started)
- [Contributing](#contributing)
- [License](#license)

---

## Vision

UltraSound Analyzer aims to make ultrasound exams **faster to review and easier to document**.

The long-term system ingests ultrasound imagery, analyzes it for quality and clinically relevant content, and produces a **structured draft report** that a doctor can review, edit, and sign. The eventual form factor is a live feed from an ultrasound source, but the **MVP delivers the same core value from a batch of uploaded image files** — no camera, no streaming, no timing logic.

The long-term goal is a reliable assistant that:
- Reduces manual note-taking and report transcription.
- Highlights frames and measurements worth a clinician's attention.
- Produces consistent, auditable reports.
- Fits into existing clinical workflows instead of replacing them.

## MVP Strategy: Batch First, Stream Later

The hardest parts of this product are **analysis quality and report generation**, not video plumbing. So the MVP deliberately separates them:

- **MVP (now):** The clinician uploads a **set of image files** (drag-and-drop, folder, ZIP, or DICOM) **or a video file**. A video is decoded into frames at a configurable time gap, producing an image set. Either way, the system analyzes the batch, selects keyframes, and generates a report. There is no live feed and no capture hardware.
- **v2 (later):** Add a live-feed capture layer that samples frames over time and feeds them into the **same analysis + reporting pipeline** built in the MVP.

This de-risks the project: we prove the analysis and reporting value first, with a simpler, testable, deterministic input. A video upload and (later) a live capture service are both just **producers** of image sets, so the analysis and report layers do not need to change.

> **Design principle:** the analysis pipeline must accept a **set of image files** as its only required input. A video is decoded into such a set upstream; streaming is an optional future producer.

## Problem Statement

Ultrasound reporting is time-consuming and highly operator-dependent. Clinicians must simultaneously scan, interpret, capture key images, take measurements, and later dictate a report from memory or from a handful of saved stills. This leads to:

- **Inconsistent documentation** between operators and sessions.
- **Lost context** because only a few frames survive the exam.
- **Time overhead** spent writing reports after the procedure.
- **Missed findings** when relevant frames are not captured or reviewed.

There is an opportunity to use computer vision to assist clinicians with image selection, quality control, measurement extraction, and report drafting — while keeping a human firmly in the loop.

## Goals and Non-Goals

### Goals (MVP — batch files)
- **Upload a set of image files** (PNG/JPG/TIFF/BMP or DICOM) **or a video file** (decoded into a sampled image set) via a web page or a form.
- Group uploads into an **exam/session** with basic metadata (patient/session ID, operator, exam type).
- **Automatically filter low-quality images** (blur, under/over-exposure, duplicates).
- Provide **image analysis** that supports (not replaces) interpretation: quality scoring, keyframe selection, region highlighting, and optional measurements.
- Generate a **structured, editable draft report** (structured JSON + human-readable HTML/PDF).
- Maintain a full **audit trail**: what was uploaded, what the model suggested, what the clinician changed, and who signed off.
- Stay **simple to build and run**: one language, one framework, one process, no external services.

### Non-Goals (for the MVP)
- Live/continuous camera or video-stream capture. *(Deferred to v2; see [Roadmap](#roadmap-batch--stream).)*
- Frame sampling by time interval. *(Meaningful only once streaming exists.)*
- Fully autonomous diagnosis or treatment recommendations.
- Replacing the clinician, the ultrasound machine's native software, or PACS.
- Multi-modality imaging (CT/MRI) — out of scope initially.
- Microservices, separate frontend apps, message brokers, or distributed infrastructure.

## Key Features

| Area | Feature | MVP? | Notes |
|------|---------|------|-------|
| Ingest | Batch image upload (drag-and-drop / folder / ZIP) | ✅ | PNG/JPG/TIFF/BMP |
| Ingest | DICOM upload (.dcm/.dicom, single- and multi-frame) | ✅ | Decoded to PNG frames via pydicom |
| Ingest | Video upload (MP4/MOV/AVI/MKV/WEBM) | ✅ | Decoded into frames via bundled FFmpeg |
| Ingest | Time-gap frame sampling from uploaded video | ✅ | Configurable per upload (default 2s) |
| Ingest | Same upload via HTML form (no JavaScript required) | ✅ | Progressive enhancement |
| Ingest | Live feed capture (camera/capture card/RTSP) | ❌ (v2) | Reuses the same analysis pipeline |
| Session | Exam/session grouping + metadata | ✅ | |
| Quality | Blur / exposure / duplicate detection | ✅ | |
| Quality | Keyframe selection | ✅ | Rank + select best images |
| Analysis | Preprocessing | ✅ | Grayscale, speckle reduction, CLAHE |
| Analysis | Region highlighting | ✅ (v0) | Annotation overlay scaffolding |
| Analysis | Optional measurements | ⚠️ | Only validated modules; not in first cut |
| Reporting | Structured findings (JSON) | ✅ | |
| Reporting | Draft report (HTML, printable PDF) | ✅ | Embeds annotated keyframes |
| Reporting | Clinician review & sign-off | ✅ | |
| Platform | RBAC & audit logs | ✅ | |
| Platform | De-identification | ✅ | For research/training use |
| Platform | Background analysis jobs | ✅ | In-process worker (no broker) |

## How It Works (Conceptual Flow)

```
 ┌──────────────────┐   ┌──────────────┐   ┌────────────────┐   ┌─────────────────┐
 │ Upload image set │──▶│ Ingest +     │──▶│ Quality Gate   │──▶│ Analysis Pipeline│
 │ (files / zip)    │   │ Session      │   │ (blur/dup/etc.)│    │ (CV / ML models) │
 └──────────────────┘   └──────────────┘   └────────────────┘   └────────┬────────┘
                                                                        │
        ┌───────────────────────┐    ┌───────────────────┐    ┌────────▼────────┐
        │ Clinician Review /    │◀───│ Report Generator  │◀───│ Structured      │
        │ Edit / Sign-off       │    │ (HTML / PDF)       │    │ Findings (JSON) │
        └───────────┬───────────┘    └───────────────────┘    └─────────────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │ Audit Log + Storage   │
        └───────────────────────┘
```

**Step-by-step:**
1. Clinician creates an exam/session and **uploads a set of image files**.
2. Every image passes through a **quality gate**; poor or duplicate images are dropped or flagged.
3. Accepted images are queued for preprocessing and analysis (handled by an in-process worker).
4. The analysis layer produces **structured findings** (quality scores, selected keyframes, optional measurements/regions).
5. A **draft report** is rendered from a Jinja template and presented with annotated keyframes.
6. The clinician edits, approves, and **signs** the report; the final artifact is stored with a full audit trail.

> **v2 (later):** replace step 1's "upload" with a capture service that produces the same image set from a live feed. Steps 2–6 are unchanged.

## System Architecture

The MVP is a **modular monolith**: a single Flask application, one codebase, one language, one process (plus an in-process background worker). It exposes server-rendered pages via Jinja2 templates and can also serve JSON for automation. No React/Next.js, no Postgres server, no Redis, no Celery, no MinIO.

### Components (all inside one Flask app)

1. **Web layer (Flask blueprints)**
   - `auth`: login/logout, roles (Flask-Login).
   - `sessions`: create exam sessions, upload images, view galleries.
   - `analysis`: trigger analysis, view findings.
   - `reports`: review, edit, sign, download.
   - Server-rendered with **Jinja2 templates** + a little vanilla JS for drag-and-drop; everything still works with plain HTML forms.

2. **Persistence**
   - **SQLite** database via Flask-SQLAlchemy (single file, zero setup).
   - **Local filesystem** for uploaded images and generated reports under `storage/`.
   - Easy to migrate to Postgres/S3 later without changing the domain code.

3. **Analysis services (plain Python modules)**
   - Preprocessing: grayscale normalization, CLAHE, speckle reduction (Lee/BM3D).
   - Quality metrics: blur (Laplacian variance), exposure (histogram), duplicates (perceptual hash).
   - Keyframe selection (quality + diversity).
   - Findings serialization to a versioned JSON schema.
   - Optional ML inference (PyTorch/MONAI) behind a model-version registry.

4. **Background worker (in-process)**
   - A `concurrent.futures.ThreadPoolExecutor` (or a single worker thread + `queue.Queue`) runs analysis jobs so uploads return immediately.
   - A `tasks` table tracks job status (`queued`, `running`, `done`, `failed`).
   - No Redis/Celery required for the MVP. Swap in a real broker later if needed.

5. **Reporting service**
   - Jinja2 template → HTML report → optional PDF via a pure-Python library (`fpdf2`) or `WeasyPrint`.
   - Embeds annotated keyframes and measurement tables.
   - Versioned artifacts (draft vs. signed) stored on disk with DB records.

6. **Audit & logging**
   - Immutable `audit_events` table (who/what/when).
   - Python `logging` to file + console; request timing middleware.

### Request/job flow (single deployment)

```
            ┌──────────────────────── Flask app (one process) ───────────────────────┐
 Browser ──▶│ Routes/Blueprints ──▶ SQLAlchemy ──▶ SQLite (file)                     │
   ▲        │        │                  │                                          │
   │        │        ├──▶ Ingest service ──┼──▶ storage/uploads/ (local files)      │
   │        │        │                     │                                        │
   │        │        └──▶ ThreadPoolExecutor ──▶ Analysis services ──▶ storage/      │
   │        │                                    (OpenCV/PyTorch)        reports/     │
   └────────┴── HTML pages (Jinja2) ◀── Reporting service (Jinja2 + PDF)             │
            └────────────────────────────────────────────────────────────────────────┘
```

Everything runs with `flask run`. Persistence and heavy work are local; the only external dependency is the Python package set.

## Technical Stack

The rule: **Python + Flask only.** No secondary language or framework, no mandatory infrastructure.

| Layer | Choice | Why |
|-------|--------|-----|
| Language | Python 3.11+ | One language for web, analysis, and reporting |
| Web framework | **Flask** | Minimal, well understood, easy to extend |
| Templates | **Jinja2** (bundled with Flask) | Server-rendered HTML, no SPA build step |
| Styling | Plain CSS or a single CSS file (optional Bootstrap via CDN) | No npm/build toolchain |
| Database | **SQLite** via Flask-SQLAlchemy | Zero-setup, file-based; Postgres later if needed |
| Migrations | Simple SQL/`db.create_all()` for MVP; Alembic only if needed | Keep it simple |
| Auth | Flask-Login + Werkzeug password hashing | Standard Flask pattern |
| Image processing | Pillow + NumPy (implemented); OpenCV/scikit-image later | Keeps v0 dependency-light |
| Video decoding | `imageio-ffmpeg` (bundled FFmpeg binary) | No system FFmpeg install; Python-only packaging |
| ML (later) | PyTorch + MONAI | Still Python |
| DICOM | pydicom + pylibjpeg (JPEG/JPEG 2000 decoding) | Pure-Python reader with optional codecs |
| Background jobs | `concurrent.futures` + `queue` (stdlib) | No broker/worker infra |
| Reports | Jinja2 HTML + `fpdf2` or `WeasyPrint` | Python-only PDF generation |
| Testing | pytest + Flask test client | Standard |
| Serving | `flask run` (dev) / `waitress` or `gunicorn` (prod) | Python WSGI server |
| Config | `.env` + `python-dotenv` | Simple |
| CI | GitHub Actions (Python only) | Lint + tests |

> No Docker required to get started. A `Dockerfile` can be added later purely as an optional deployment convenience; it does not introduce a new application technology.

## Data, Privacy, and Compliance

Ultrasound data and reports are **sensitive personal health information (PHI)**. Expect to comply with HIPAA (US), GDPR (EU), and local medical-device regulations.

- **Encryption**: TLS in transit (reverse proxy); encryption at rest for the SQLite file and `storage/` (disk-level encryption or app-level for sensitive fields).
- **Access control**: RBAC with least-privilege roles (technician, reviewing clinician, admin, auditor).
- **Audit logging**: Append-only `audit_events` table, tamper-evident by convention (no updates/deletes).
- **De-identification**: Pipeline for stripping PHI before research/training use (metadata scrubbing, hashing identifiers; image content may still contain PHI).
- **Data retention**: Configurable retention and secure deletion of files/rows.
- **Consent**: Track patient consent where required.
- **Human-in-the-loop**: No output is final without clinician sign-off.
- **Regulatory posture**: Determine early whether the product is a Software as a Medical Device (SaMD); plan a Quality Management System (QMS, e.g., ISO 13485) and risk management (ISO 14971) if pursuing clinical deployment.
- **Model governance**: Version, document, and validate every model; record training data provenance; monitor drift.
- **Single-instance caveat**: SQLite + local files assume one app instance. If horizontal scaling is ever required, move to Postgres + object storage (domain code should stay unchanged).

## Repository Structure

A single Flask application package with clear internal boundaries (services are plain modules, not microservices).

```
ultrasound_analyzer/
├── README.md
├── requirements.txt
├── .env.example
├── wsgi.py                    # entrypoint: create_app()
├── app/
│   ├── __init__.py            # application factory
│   ├── config.py              # settings from env
│   ├── extensions.py          # db, login manager
│   ├── models.py              # Session, Image, Finding, Report, User, AuditEvent, Task
│   ├── blueprints/
│   │   ├── auth.py
│   │   ├── sessions.py        # create session + upload + gallery
│   │   ├── analysis.py        # trigger/view findings
│   │   └── reports.py         # review/edit/sign/download
│   ├── services/
│   │   ├── ingest.py          # validation, metadata, storage
│   │   ├── quality.py         # blur/exposure/duplicate metrics
│   │   ├── preprocess.py      # normalization, CLAHE, speckle
│   │   ├── keyframes.py       # selection/ranking
│   │   ├── analysis.py        # orchestrates the pipeline, writes findings
│   │   └── reporting.py       # Jinja2 HTML + PDF
│   ├── tasks.py               # in-process worker (ThreadPoolExecutor)
│   ├── templates/             # Jinja2 pages/partials
│   └── static/                # css, minimal js
├── models/
│   └── registry/              # model metadata + versions (weights git-ignored)
├── storage/                   # (git-ignored) uploads/ and reports/
├── tests/
│   ├── test_ingest.py
│   ├── test_quality.py
│   ├── test_analysis.py
│   └── test_reports.py
└── scripts/
    └── seed_demo.py           # load a sample image set for demos
```

## Detailed Project Plan

Phases have concrete deliverables and acceptance criteria. The capture/streaming phase is deferred until after the batch MVP is validated. Timelines assume a small team (1–3 engineers + 1 clinical advisor) and are indicative.

### Phase 0 — Discovery, Compliance, and Foundations (Weeks 1–2)

**Objectives:** De-risk the idea, lock scope, and stand up a single Flask skeleton.

- [ ] Define the **target clinical use case** (e.g., a specific exam type) and user personas (sonographer, radiologist, reviewing clinician).
- [ ] Interview 2–3 clinicians; document current reporting workflow pain points.
- [ ] Decide the **image formats** to support in the MVP (PNG/JPG/TIFF/BMP, DICOM) and where sample image sets come from.
- [ ] Draft a **regulatory classification memo** (is this SaMD? which risk class?).
- [ ] Draft a **data privacy impact assessment** and PHI handling policy.
- [ ] Record key decisions as short ADRs (stack, storage, background jobs).
- [ ] Scaffold the Flask app factory, config, blueprints, SQLite, and `requirements.txt`.
- [ ] Add pytest, a linter/formatter (ruff + black), and a CI job (Python only).

**Deliverables:** scope doc, compliance memo, ADRs, runnable Flask skeleton.
**Done when:** a new contributor can clone, `pip install -r requirements.txt`, and `flask run` a welcome page in < 10 minutes.

### Phase 1 — Batch Ingest MVP (Weeks 3–5)

**Objectives:** Reliably accept a set of image files and group them into a session.

- [ ] `POST /sessions` create an exam session (patient/session id, operator, exam type, notes).
- [ ] `POST /sessions/<id>/upload` accept **multiple files**, **ZIP archives**, and **DICOM**.
- [ ] No-JS fallback: plain HTML multipart form works; add drag-and-drop as enhancement.
- [ ] Image validation: format, dimensions, corruption, size limits; reject with clear messages.
- [ ] Parse EXIF and **DICOM** (pydicom), converting single- and multi-frame pixel data to PNG.
- [ ] Save files under `storage/uploads/<session_id>/`; create `Image` rows.
- [ ] Gallery page listing uploaded images with thumbnails.
- [ ] CLI/script to upload a folder for automated testing.
- [ ] Tests for upload, validation, and storage.

**Deliverables:** working batch ingest + upload page + gallery.
**Done when:** a folder of 50+ images uploads, validates, and persists with correct session linkage.

### Phase 2 — Storage, Sessions, and Quality Gate (Weeks 5–7)

**Objectives:** Make uploaded data usable and filtered.

- [ ] Define versioned JSON schemas for `ImageMetadata`, `Session`, `StructuredFindings` (plain dataclasses/dicts + validation).
- [ ] Implement **quality metrics**: blur (Laplacian variance), exposure (histogram), duplicates (perceptual hash).
- [ ] Implement a **quality gate** with configurable thresholds; drop/flag poor images.
- [ ] Add the **in-process worker**: a `Task` row per analysis job, picked up by the worker thread.
- [ ] Show quality badges and job status in the gallery.
- [ ] Add retention config and a cleanup script (dry-run first).

**Deliverables:** image storage + quality filtering + gallery status.
**Done when:** duplicate/blurred images are reliably filtered and the UI shows quality + job status.

### Phase 3 — Analysis Pipeline v0 (Weeks 7–10)

**Objectives:** Produce preprocessing + keyframe selection + structured findings.

- [ ] Preprocessing: grayscale normalization, CLAHE, speckle reduction (Lee/BM3D).
- [ ] **Keyframe selection**: rank by quality + diversity; select top-K representative images.
- [ ] Produce a `StructuredFindings` JSON (quality scores, selected keyframes, order).
- [ ] Add annotation overlay scaffolding (regions/measurements as pluggable modules).
- [ ] Store findings; render them on an analysis page.
- [ ] Establish an **evaluation harness**: label a small golden set and measure keyframe precision.
- [ ] Add model registry scaffolding (versioned metadata, even with no ML model yet).

**Deliverables:** analysis pipeline + keyframe selection + findings page + eval harness.
**Done when:** an uploaded set runs end-to-end through the worker and produces stable, versioned findings.

### Phase 4 — Report Generation v0 (Weeks 10–12)

**Objectives:** Turn findings into a clinician-usable draft report.

- [ ] Create a `report.html` Jinja template (metadata, quality summary, keyframes, optional measurements, notes).
- [ ] Add **PDF export** via `fpdf2` (or `WeasyPrint`) with embedded annotated keyframes.
- [ ] Build the **review & edit page**: edit findings/notes, reorder keyframes, approve.
- [ ] Implement **sign-off** with user identity + timestamp + append-only audit event.
- [ ] Version report artifacts (draft → signed) on disk with DB records.
- [ ] Add authenticated download of the signed PDF.

**Deliverables:** report template + PDF + review/sign-off flow.
**Done when:** a clinician can review a draft, edit it, sign it, and download the signed PDF with an audit trail.

### Phase 5 — ML Model Integration (Weeks 12–18)

**Objectives:** Add clinically meaningful, validated analysis modules.

- [ ] Pick **one focused task** (e.g., a single anatomical measurement or region segmentation) with clear clinical value.
- [ ] Curate and de-identify a labeled dataset; document provenance and consent.
- [ ] Establish training/eval splits and baseline metrics; write an evaluation protocol.
- [ ] Train/prototype with PyTorch/MONAI (or integrate an existing validated model).
- [ ] Integrate inference behind the model registry with version pinning.
- [ ] Add **uncertainty/confidence** reporting and out-of-distribution flags.
- [ ] Add a model card (intended use, limitations, metrics, training data).
- [ ] Validate against the golden set; document performance and failure modes.

**Deliverables:** one validated analysis module + model card + eval report.
**Done when:** the module meets pre-defined accuracy thresholds on the golden set and is documented.

> **Important:** Do not present ML output as diagnosis. Surface it as an assistive suggestion with confidence and require clinician confirmation.

### Phase 6 — UI & Workflow Polish (Weeks 14–18, overlapping)

**Objectives:** Make the product usable in a real workflow, staying server-rendered.

- [ ] Polished upload → gallery → review → report flow.
- [ ] Gallery with filtering, zoom, and quality indicators.
- [ ] Findings review with inline annotation viewing.
- [ ] Report editor with autosave (small fetch call) and validation.
- [ ] RBAC-aware templates (hide/disable by role).
- [ ] Accessibility and keyboard navigation basics.
- [ ] Usability testing with clinicians; capture feedback and iterate.

**Deliverables:** polished Flask UI.
**Done when:** a clinician can complete upload → review → sign-off without engineer assistance.

### Phase 7 — Security, Compliance, and Hardening (Weeks 18–22)

**Objectives:** Prepare for responsible pilot use.

- [ ] Threat model and security review; remediate findings.
- [ ] Verify TLS in transit and encryption at rest for SQLite + `storage/`.
- [ ] Secrets via environment variables; never in code.
- [ ] RBAC + audit log review; enforce append-only access.
- [ ] De-identification pipeline tested (metadata scrub + verification).
- [ ] Backup/restore and disaster-recovery drills (copy DB + `storage/`).
- [ ] Performance/load testing; define SLOs.
- [ ] QMS/documentation groundwork if pursuing regulatory clearance (ISO 13485/14971 templates).
- [ ] Basic penetration test (internal or third-party).

**Deliverables:** security & compliance readiness report.
**Done when:** critical/high security findings resolved; audit and de-identification verified.

### Phase 8 — Pilot and Validation (Weeks 22–28)

**Objectives:** Learn from real use in a controlled setting.

- [ ] Run a small, supervised pilot on non-diagnostic or consented retrospective image sets.
- [ ] Collect metrics: time saved, report completeness, clinician edits, error rates.
- [ ] Conduct a structured **clinical evaluation**; document results.
- [ ] Iterate on models and UX based on findings.
- [ ] Produce a validation report and a go/no-go decision for broader deployment.

**Deliverables:** pilot report + validation evidence.
**Done when:** objective improvement demonstrated and a documented decision on next steps exists.

### Phase 9 — Live Stream Capture (v2, Post-MVP, Weeks 28+)

**Objectives:** Add continuous capture **without changing the analysis/reporting pipeline**.

- [ ] Implement a `VideoSource` abstraction (webcam via OpenCV, RTSP via GStreamer/FFmpeg).
- [ ] Add an HDMI/USB capture-card source profile.
- [ ] Implement configurable time-gap frame sampling.
- [ ] Write captured frames into the **same ingest path** used by uploads (same `Image` rows + worker).
- [ ] Add a live preview page and session controls.
- [ ] Reuse the existing quality gate to drop poor streamed frames.
- [ ] End-to-end test: live capture → analysis → report parity with the batch path.

**Deliverables:** capture module + live preview.
**Done when:** a live session produces the same structured findings and report quality as an equivalent batch upload.

## Milestones and Timeline

| Milestone | Target | Key Outcome |
|-----------|--------|-------------|
| M0 — Foundations | Week 2 | Flask skeleton + scope + compliance memo |
| M1 — Batch Ingest MVP | Week 5 | Reliable multi-file upload + sessions |
| M2 — Quality & Worker | Week 7 | Filtered images + gallery + in-process jobs |
| M3 — Analysis v0 | Week 10 | Keyframes + structured findings |
| M4 — Reporting v0 | Week 12 | Draft + signed PDF workflow |
| M5 — ML Module | Week 18 | One validated analysis module |
| M6 — Usable App | Week 18 | End-to-end clinician workflow |
| M7 — Hardening | Week 22 | Security/compliance readiness |
| M8 — Pilot | Week 28 | Validation report + go/no-go |
| M9 — Live Stream (v2) | Week 28+ | Streaming feeds the same pipeline |

## Definition of Done

A feature is done when it has:
- Tests (pytest) passing in CI.
- Docs/ADR updated when it changes architecture or data contracts.
- Privacy/security reviewed (no PHI leakage in logs).
- Observable (logging/status) and error-handled.
- Reviewed by at least one other engineer (and a clinician where clinically relevant).

## Success Metrics

**Engineering**
- Upload success rate ≥ 99% for valid image sets.
- p95 analysis latency within target (e.g., < 30s per 50-image set).
- Zero critical security findings open.

**Product / Clinical**
- ≥ 30% reduction in report-writing time (clinician survey + timing).
- ≥ 90% of draft reports accepted with only minor edits.
- High clinician trust score for keyframe selection.
- Measurable agreement with clinician ground truth for the validated module.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Input image quality varies wildly | Poor analysis accuracy | Quality gate + upload guidance; prefer native DICOM exports |
| Regulatory classification unknown | Blocks deployment | Early SaMD assessment; engage regulatory consultant |
| ML generalizes poorly across devices/operators | Unreliable output | Multi-vendor data, validation sets, confidence flags, human review |
| Scarcity of labeled data | Delays ML | Start with classical CV; partner for annotations; synthetic augmentation |
| PHI leakage / breach | Legal + trust | Encryption, RBAC, audit, de-identification, pen testing |
| Clinical liability | Legal exposure | Decision-support framing, sign-off requirement, disclaimers |
| Scope creep | Slipped timeline | Lock MVP to batch files; defer streaming explicitly |
| Flask monolith doesn't scale horizontally | Limits later growth | Keep services decoupled as plain modules; move to Postgres/object storage/real queue when needed |
| In-process worker lost on restart | Stuck jobs | Mark `running` jobs stale on boot and requeue; process synchronously if queue is empty |
| Batch-only assumptions leak into v2 | Costly rework later | Keep the pipeline's only input an "image set"; streaming writes to the same ingest path |

## Roadmap: Batch → Stream

```
MVP (batch)                 v2 (stream)
─────────────               ───────────────────────────
Upload files  ──┐           Live feed ──▶ Frame sampler
                │                             │
                ▼                             ▼
        ┌───────────────────────────────────────────┐
        │  Shared analysis + reporting pipeline     │
        │  (quality → findings → review → sign-off) │
        └───────────────────────────────────────────┘
```

The deliberate boundary: **an image set is the contract**. Batch upload and live capture are both just producers of image sets, and both write into the same Flask ingest path.

## Open Questions

1. **Image source for the MVP:** Are clinicians able to export a set of still images (PNG/JPG) or DICOM files from the ultrasound machine? This is the critical assumption for the batch MVP.
2. **Target exam type:** Which specific ultrasound exams should the MVP support?
3. **Report format:** Does it need to match an existing clinical report template or integrate with an EHR/PACS?
4. **Regulatory path:** Is a cleared medical device required, or is this an internal research/prototype tool?
5. **Data access:** What consented/retrospective image sets are available for development and validation?
6. **Deployment:** Will the single Flask instance run on a clinic workstation or a small on-prem server? (SQLite + local files assume one instance.)
7. **Collaboration:** Do we need an LLM for narrative drafting, or are structured templates sufficient?
8. **Eventual streaming:** Which live source matters most (camera at screen, capture card, DICOM stream)? This informs the v2 design even though it is out of MVP scope.

## Getting Started

> **MVP v0 is implemented.** A working batch upload → quality analysis → keyframe selection → reviewable report → sign-off flow is in place. Multilingual (English, Hebrew, Arabic) with right-to-left layout, one framework, no external services.

### What works today
- Create an exam session.
- Upload a set of images (multi-select or a `.zip` of PNG/JPG/TIFF/BMP/DICOM).
- Upload **DICOM** files (`.dcm`/`.dicom`, single- or multi-frame); each frame is decoded to PNG via pydicom (with pylibjpeg for compressed pixel data) before analysis.
- Upload a **video** (MP4/MOV/AVI/MKV/WEBM); it is decoded into frames at a chosen time gap (default 2s, up to a frame cap) using a pip-bundled FFmpeg — no system install.
- Automatic quality analysis: sharpness (variance-of-Laplacian), exposure/contrast, duplicate detection (difference hash).
- Keyframe selection and a quality summary.
- **AI-drafted report findings**: the selected keyframes plus the quality analysis are sent to a vision-capable model (Groq or xAI Grok, auto-detected from the API key) to generate the medical findings as plain prose, with no heading or image-quality commentary. Clinicians can regenerate or edit the draft, then sign. With no API key configured, a deterministic offline narrative states that no clinical findings could be generated and summarizes the image count; any OpenAI-compatible endpoint can be substituted.
- Sign-off with an append-only audit event; signed reports lock further edits.
- Per-session report language (English, Hebrew, Arabic); the whole UI and the generated report follow it, including right-to-left layout.
- Doctor-only report view: the on-screen and printable reports contain the report narrative, patient header, and signature — the quality summary and keyframes live on the session analysis page.
- Printable report view (use the browser's "Print → Save as PDF").

### Run it
```bash
# Clone
git clone <repo-url> && cd ultrasound_analyzer

# Install (Python only)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Optional: configure thresholds / secret
cp .env.example .env

# Run (SQLite + local storage are created automatically)
flask --app wsgi run --debug
# open http://127.0.0.1:5000
```

Optional production serve: `waitress-serve --call wsgi:create_app` (Python WSGI server).

### AI report configuration
Reporting works offline out of the box via a deterministic narrative. Two providers are supported and **auto-detected from the API key**:

| Provider | Key prefix | Default endpoint | Default vision model |
| --- | --- | --- | --- |
| **Groq** (groq.com, fast open-model inference) | `gsk_` | `https://api.groq.com/openai/v1` | `qwen/qwen3.8-27b` |
| **xAI Grok** (docs.x.ai) | `xai-` | `https://api.x.ai/v1` | `grok-4.7` |

> Groq and Grok are different services. A `gsk_...` key only works with Groq; a `xai-...` key only works with xAI.

```bash
# Groq (vision-capable)
GROQ_API_KEY=gsk_...
LLM_MODEL=qwen/qwen3.8-27b

# or xAI Grok
XAI_API_KEY=xai-...
LLM_MODEL=grok-4.7

LLM_TIMEOUT=30
```

The model is **vision-enabled**: the selected keyframe images are sent, together with the quality metrics, so it can write the medical findings as plain prose without a heading or image-quality complaints. The report is written in the session's language (English, Hebrew, or Arabic). If the call fails or no key is set, the offline narrative states that no clinical findings could be generated and summarizes the image count.

The endpoint is OpenAI-compatible, so another provider or a local server works too by overriding the base URL:

```bash
LLM_BASE_URL=http://localhost:11434/v1   # Ollama, for example
LLM_MODEL=llama3.1
```

Image sharing is configurable with `LLM_INCLUDE_IMAGES` (default `true`), `LLM_MAX_IMAGES` (3) and `LLM_IMAGE_MAX_PX` (1024). Set `LLM_INCLUDE_IMAGES=false` to send only quality metrics. **PHI warning:** do not send patient images to a third-party provider without an appropriate agreement — use a local/on-prem endpoint for real patient data.

### Tests and lint
```bash
pip install -r requirements-dev.txt
pytest -q
ruff check .
black --check .
```

### Next up (not yet implemented)
- In-process background worker for large uploads (currently video/image processing is synchronous on upload).
- PDF export server-side (currently the printable view is used).
- Authentication/roles (currently a single-user prototype).
- DICOM ingestion and ML analysis modules.


## Contributing

- Follow the [Definition of Done](#definition-of-done).
- Keep PRs focused; link issues and ADRs.
- Stay within the Python/Flask stack; do not add a JS framework or external service without an ADR.
- Never commit PHI, secrets, or model weights with patient data.
- Run `ruff`, `black`, and `pytest` before opening a PR.

## License

License TBD. Given the clinical and regulatory context, choose deliberately (and consult counsel) before publishing or distributing.

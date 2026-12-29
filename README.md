# NEBULA OS – AI Intelligence Helmet

NEBULA OS is a **software-only hackathon prototype** for exploring an AI-assisted helmet experience. All development and demonstrations run on a laptop. The project does not include physical helmet hardware, embedded firmware, hardware drivers, or physical sensor integrations.

> This repository provides project structure and starter configuration. Product features are not implemented, and no AI models or sample data are bundled.

## Architecture at a glance

- **Frontend (`frontend/`)**: React and TypeScript dashboard, built with Vite and styled with Tailwind CSS. Recharts is available for future dashboard visualizations.
- **Backend (`backend/`)**: Python service boundary based on FastAPI and Pydantic. Planned areas include API integration, event delivery, simulation, and modular services.
- **Contracts (`contracts/`)**: Shared, versionable schemas and examples for messages crossing module boundaries. Event documentation distinguishes `real`, `simulated`, and `fallback` data.
- **Laptop-based inputs**: YOLO26s and OpenCV may process laptop webcam input or prerecorded videos. Helmet-related environmental and motion information may be simulated for demonstrations and testing. Voice AI is a software-based module.
- **Resource monitoring**: The planned Resource Manager monitors actual laptop resources where supported. It must not invent hardware-specific measurements.
- **Assets and evaluation (`data/`, `models/`, `benchmarks/`)**: Reserved locations for demonstration inputs, model artifacts, and benchmark reports. Simulated content must be clearly labeled and distinguished from real data.
- **Docs (`docs/`)**: Architecture, ownership, contract, workflow, and demo safety guidance.

A planned event path is: voice and vision modules publish typed events; context and policy modules interpret them; the resource manager reports laptop system state; the backend exposes integrated state and events to the dashboard. This is a design direction, not an implemented or validated runtime.

## Technology stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Recharts
- Backend: Python, FastAPI, Pydantic, WebSockets (planned), SQLite (planned)
- AI and system modules: YOLO26s and OpenCV, software-based offline voice AI, context engine, policy engine, resource manager (planned)

## Getting started

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Backend dependencies

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

The backend entry point is a scaffold only; there is no API to run yet. Copy `.env.example` to `.env` when local configuration is needed. Never commit `.env` or secrets.

## Team workflow

Five members work on separate feature branches and submit pull requests to `main`. Do not commit generated model weights, local databases, recordings, or secrets. Coordinate shared interface changes through `contracts/` and `docs/EVENT_CONTRACTS.md`. See [team ownership](docs/TEAM_OWNERSHIP.md) and [development workflow](docs/DEVELOPMENT_WORKFLOW.md).

## Repository map

See `docs/ARCHITECTURE.md` for module boundaries and `docs/DEMO_AND_SAFETY_BOUNDARY.md` for the demo boundary. The initial `main` branch is intended to hold only this agreed scaffold and its starter documentation/configuration.

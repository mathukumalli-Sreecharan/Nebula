# NEBULA OS – AI Intelligence Helmet

NEBULA OS is a hackathon project scaffold for an AI-assisted helmet system. The repository is organized so five team members can build and review their modules independently, then integrate them through documented API and event contracts.

> This initial commit contains project structure and starter configuration only. Vision, voice, context, policy, resource, and dashboard features are not implemented, and no models or sample data are included.

## Architecture at a glance

- **Frontend (`frontend/`)**: React and TypeScript dashboard, built with Vite and styled with Tailwind CSS. Recharts is available for future dashboard visualizations.
- **Backend (`backend/`)**: Python service boundary based on FastAPI and Pydantic. Planned areas include API integration, persistence, event delivery, and modular services.
- **Contracts (`contracts/`)**: Shared, versionable schemas and examples for messages crossing module boundaries.
- **Assets and evaluation (`data/`, `models/`, `benchmarks/`)**: Reserved locations for approved inputs, model artifacts, and benchmark reports; these directories are intentionally empty.
- **Docs (`docs/`)**: Architecture, ownership, contract, workflow, and demo safety guidance.

A planned event path is: input modules (voice and vision) publish typed events; the context and policy modules interpret them; the resource manager reports system state; the backend exposes integrated state and events to the dashboard. This is a design direction, not an implemented or validated runtime.

## Technology stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Recharts
- Backend: Python, FastAPI, Pydantic, WebSockets (planned), SQLite (planned; Python standard library is sufficient for the initial boundary)
- AI and system modules: YOLO26s and OpenCV, offline voice AI, context engine, policy engine, resource manager (planned)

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

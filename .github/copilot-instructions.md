# GitHub Copilot Instructions

## Project shape

NEBULA OS is a modular hackathon scaffold. The frontend is an independent React/TypeScript/Vite app in `frontend/`; the backend is an independent Python/FastAPI service in `backend/`. Shared event interfaces live in `contracts/`. Read `docs/ARCHITECTURE.md`, `docs/TEAM_OWNERSHIP.md`, and `docs/EVENT_CONTRACTS.md` before proposing cross-module changes.

## Module ownership

- Member 1: system architecture, backend, event bus, API integration (`backend/app/api/`, `core/`, `database/`, `schemas/`, `contracts/`).
- Member 2: offline voice AI (`backend/app/services/voice/`, `frontend/src/features/voice/`).
- Member 3: YOLO26s/OpenCV vision (`backend/app/services/vision/`, `frontend/src/features/vision/`).
- Member 4: context, policy, resource management (corresponding backend services and frontend features).
- Member 5: dashboard, TypeScript, Recharts, QA and benchmarks (`frontend/`, `benchmarks/`).

## Conventions

- Keep frontend and backend independently organized and runnable; do not mix Python into frontend or UI concerns into backend services.
- Keep each module behind a small interface and use versioned shared contracts for communication. Avoid coupling modules through internal imports.
- Use typed Python interfaces and Pydantic models at backend boundaries; use TypeScript types at frontend boundaries.
- Keep reusable UI in `components/common` or `components/layout`; keep domain-specific UI in its `features/` folder.
- Keep configuration in environment variables with safe defaults. Never add secrets, model weights, databases, recordings, or generated artifacts to source control.
- Do not claim a module works unless it is implemented and verified. Avoid creating fake operational features or downloading/training models unless explicitly requested.
- Preserve the five ownership boundaries and coordinate shared contract changes through review.

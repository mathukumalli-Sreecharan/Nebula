# Team Ownership

Exactly five members own the following areas. Keep changes in the relevant module and coordinate shared contract changes with Member 1.

| Member | Responsibility | Primary locations |
| --- | --- | --- |
| 1 | System architecture, backend, event bus, API integration | `backend/app/api/`, `core/`, `database/`, `schemas/`, `main.py`, `contracts/` |
| 2 | Offline Voice AI | `backend/app/services/voice/`, `frontend/src/features/voice/` |
| 3 | YOLO26s and OpenCV computer vision | `backend/app/services/vision/`, `frontend/src/features/vision/` |
| 4 | Context Engine, Policy Engine, Resource Manager | `backend/app/services/context/`, `policy/`, `resource/` and matching frontend feature folders |
| 5 | React dashboard, TypeScript, Recharts, QA and benchmark reporting | `frontend/src/` (dashboard/common/layout), `frontend/src/tests/`, `benchmarks/` |

## Shared work

- Agree on event shape and versioning in `contracts/` before producers and consumers integrate.
- Keep each module's public boundary small and document it; avoid importing another member's internal implementation.
- Put cross-cutting integration changes behind review with affected owners.
- Do not add model files, real secrets, or unapproved user data to Git.

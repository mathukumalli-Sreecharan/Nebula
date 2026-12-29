# Architecture

## Project boundary

NEBULA OS is a software-only hackathon prototype. Development and demonstrations run on a laptop; this repository does not include physical helmet hardware, embedded firmware, hardware drivers, or physical sensor integrations. Helmet-related environmental and motion information can be supplied as clearly labeled simulated inputs.

## Module boundaries

- **API and event integration (Member 1):** FastAPI composition, shared event transport, WebSocket boundary, configuration, and integration across modules.
- **Offline voice (Member 2):** Software-based voice processing boundary and voice-originated event proposals under `backend/app/services/voice/` and `frontend/src/features/voice/` where applicable.
- **Vision (Member 3):** YOLO26s/OpenCV processing boundary for laptop webcam input or prerecorded video, and vision-originated event proposals under `backend/app/services/vision/` and `frontend/src/features/vision/`.
- **Context, policy, resources (Member 4):** Separate service packages under `backend/app/services/context/`, `policy/`, and `resource/`; each consumes and emits documented contracts. Resource Manager monitoring concerns actual laptop resources where supported.
- **Dashboard and QA (Member 5):** React dashboard, visualizations, frontend checks, simulation presentation, and benchmark reporting under `frontend/` and `benchmarks/`.

## Simulation and integration direction

`backend/app/simulation/scenarios/` and `generators/` reserve space for future simulated scenarios and event-generation utilities. `mock_events.py` is a module reservation only. `data/scenarios/` stores future scenario data, and `frontend/src/features/simulation/` reserves a frontend feature boundary. No simulation logic is implemented yet.

Keep module implementation behind its owned package. Cross-module communication should use the shared event envelope and reviewed contracts, rather than importing another feature's internal implementation. Member 1 owns the integration boundary. Frontend services should communicate through API-facing abstractions, not directly couple feature components to backend internals.

## Persistence and transport

SQLite and WebSockets are planned technology choices, not configured or implemented in this scaffold. Decide concrete schemas, lifecycle, reconnect behavior, and event delivery guarantees in the relevant contracts before integration.

## Dependency direction

Feature modules may depend on shared contracts and stable core interfaces. Shared core must not depend on feature modules. UI feature folders own their presentation; common and layout components remain reusable and domain-light.

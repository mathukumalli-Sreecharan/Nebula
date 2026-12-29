# Event Contracts

`contracts/event.schema.json` defines the initial shared event envelope. It is intentionally generic; module owners should propose specific payload schemas before implementing producers or consumers. This document describes data classification for event proposals without changing the current schema.

## Data modes

Every event and displayed result should make its data mode clear:

- **`real`**: Information actually collected or processed by software, such as a webcam frame processed by vision software or laptop resource values read from supported operating-system interfaces.
- **`simulated`**: Information generated for demonstrations or testing, including simulated helmet motion, environmental conditions, or vehicle detections. Simulated vehicle detections must never be presented as real detections.
- **`fallback`**: Information or behavior used when a real service is unavailable. Clearly identify fallback output and its source; do not imply that it is a live measurement.

Keep mode labels visible when events are logged, shown in the dashboard, exported, or used in demonstrations. Do not infer that an event is real merely because it came through a software module.

## Envelope fields

- `event_id`: unique event identifier (UUID string)
- `event_type`: stable, namespaced event name
- `occurred_at`: ISO 8601 date-time
- `source`: module or component that produced the event
- `schema_version`: semantic version of the event contract
- `correlation_id`: optional identifier for related events or requests
- `payload`: event-specific object, defined by the relevant contract

The current envelope schema has no `data_mode` property. Preserve it as-is for now; coordinate any future schema change with Member 1 and version the contract deliberately.

## Change process

Coordinate changes with Member 1. Add versioned examples under `contracts/examples/`, document compatibility expectations, and avoid silently repurposing fields. Decide transport-specific guarantees separately; the envelope does not imply delivery, ordering, or persistence behavior.

# Event Contracts

`contracts/event.schema.json` defines the initial shared event envelope. It is intentionally generic; module owners should propose specific payload schemas before implementing producers or consumers.

## Envelope fields

- `event_id`: unique event identifier (UUID string)
- `event_type`: stable, namespaced event name
- `occurred_at`: ISO 8601 date-time
- `source`: module or component that produced the event
- `schema_version`: semantic version of the event contract
- `correlation_id`: optional identifier for related events or requests
- `payload`: event-specific object, defined by the relevant contract

## Change process

Coordinate changes with Member 1. Add versioned examples under `contracts/examples/`, document compatibility expectations, and avoid silently repurposing fields. Decide transport-specific guarantees separately; the envelope does not imply delivery, ordering, or persistence behavior.

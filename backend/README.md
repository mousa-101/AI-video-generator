# Director and service boundary

Phase 2 owns API versioning, pairing, asset validation, local inference, plan revisions, ownership checks and the CLI. Use a constrained local model and validate every field before saving a plan. Store references by asset ID. A model prediction never grants permission to access a file, launch a process or contact a host.

The client approves an immutable revision. A stale revision conflicts with the current plan. Provide a capability response when local models or workers are missing. See the [network contract](../docs/ARCHITECTURE.md).

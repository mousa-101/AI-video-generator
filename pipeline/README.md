# Execution and recovery

Phase 2 owns persisted job state, scene dependencies, bounded scheduling, progress, cancellation, narration, subtitles, assembly and output checks. Validate a directed acyclic graph before dispatch. Persist leases and attempts so a lost network response does not create duplicate work. Reuse assets only when the normalized scene inputs, dependencies and renderer versions match.

Publish a completed file only after validation. Preserve healthy outputs on partial failure. Record actual scene durations, language, renderer identity and synchronization measurements for the [acceptance cases](../docs/ACCEPTANCE.md).

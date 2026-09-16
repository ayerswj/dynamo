Publish effective manifests for the legacy deployment corpus under `/app/data/`.

Write `/app/output/migrated_services.json` as a JSON array sorted by `service_id`. Each record must contain exactly: `service_id`, `runtime`, `entrypoint`, `env`, `scaling`, `dependencies`, `deprecated`.

Write `/app/output/migration_report.json` with exactly:
- `total_services` (integer count)
- `deprecated_services` (integer count of records where `deprecated` is true)
- `services_with_runtime_warnings` (sorted `service_id` list)
- `services_with_swapped_scaling` (sorted `service_id` list)
- `services_with_removed_legacy_deps` (sorted `service_id` list)
- `services_with_resolved_aliases` (sorted `service_id` list)
- `services_with_inheritance` (sorted `service_id` list)
- `services_with_grace_period` (sorted `service_id` list)
- `services_with_coerced_stale_days` (sorted `service_id` list)

Both outputs must be valid JSON and end with a trailing newline.

You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

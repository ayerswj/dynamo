import json
from pathlib import Path
from typing import Optional


DATA_DIR = Path("/app/data")
SERVICES_DIR = DATA_DIR / "services"
OUTPUT_DIR = Path("/app/output")


def load_json(path: Path):
    return json.loads(path.read_text())


def normalize_source(service: dict, schema_notes: dict, policy: dict) -> dict:
    version = str(service.get("schema_version", 1))
    mapping = schema_notes["schema_versions"][version]
    start_cmd = service[mapping["start_cmd_field"]]
    dependencies = list(service[mapping["dependencies_field"]])
    stale_field = policy["deprecation"]["stale_field"]
    stale_raw = service[stale_field]
    coerced = False
    if policy.get("stale_field_coerce_numeric_strings") and isinstance(stale_raw, str):
        stale_raw = int(stale_raw)
        coerced = True
    return {
        "service_id": service["service_id"],
        "inherits_from": service.get("inherits_from"),
        "runtime": service["runtime"],
        "start_cmd": start_cmd,
        "status": service["status"],
        "last_deploy_days_ago": stale_raw,
        "stale_coerced": coerced,
        "flags": list(service.get("flags", [])),
        "env": dict(service.get("env", {})),
        "autoscale": service.get("autoscale"),
        "dependencies": dependencies,
    }


def normalize_entrypoint(start_cmd: str, examples: list[dict]) -> str:
    normalized = " ".join(start_cmd.split())
    for example in examples:
        before = example["input"].get("start_cmd")
        if before is not None and " ".join(before.split()) == normalized:
            return example["output"]["entrypoint"]
    return normalized


def resolve_env_inherits(env: dict, schema_notes: dict, policy: dict) -> dict:
    prefix = schema_notes["env_inherit_prefix"]
    source = policy[schema_notes["env_inherit_source"]]
    resolved = {}
    for key, value in env.items():
        if isinstance(value, str) and value.startswith(prefix):
            inherit_key = value[len(prefix) :]
            resolved[key] = source[inherit_key]
        else:
            resolved[key] = value
    return resolved


def resolve_scaling(autoscale, policy: dict, swapped: list, service_id: str, parent_scaling=None):
    defaults = policy["scaling_defaults"]
    if autoscale is None:
        if parent_scaling is not None:
            return dict(parent_scaling)
        return dict(defaults["when_autoscale_null"])

    scaling = {"min": autoscale["min"], "max": autoscale["max"]}
    if defaults.get("swap_when_min_gt_max") and scaling["min"] > scaling["max"]:
        scaling["min"], scaling["max"] = scaling["max"], scaling["min"]
        swapped.append(service_id)
    return scaling


def build_env(service: dict, parent_migrated: Optional[dict], policy: dict, schema_notes: dict):
    if parent_migrated is not None:
        env = dict(parent_migrated["env"])
    else:
        env = dict(policy["global_env"])

    child_env = resolve_env_inherits(service.get("env", {}), schema_notes, policy)
    env.update(child_env)

    override = policy["auth_override"]
    if override["flag"] in service.get("flags", []):
        if not (override.get("skip_when_child_sets_auth_mode") and "AUTH_MODE" in service.get("env", {})):
            env.update(override["env"])
    return env


def clean_dependencies(service_id: str, deps: list[str], policy: dict, resolved_aliases: list, flags: list[str]):
    aliases = policy["dependency_aliases"]
    rules = policy["dependency_rules"]
    seen = set()
    cleaned = []
    removed_legacy = False
    used_alias = False
    allow_aliases = rules.get("require_flag_for_aliases") in flags

    for dep in deps:
        if rules["remove_self"] and dep == service_id:
            continue
        if allow_aliases and dep in aliases:
            dep = aliases[dep]
            used_alias = True
        elif rules.get("drop_dependencies_with_prefix") and dep.startswith(
            rules["drop_dependencies_with_prefix"]
        ):
            removed_legacy = True
            continue
        if dep not in seen:
            cleaned.append(dep)
            seen.add(dep)
    if used_alias:
        resolved_aliases.append(service_id)
    return cleaned, removed_legacy


def topological_order(services: list[dict]) -> list[dict]:
    by_id = {svc["service_id"]: svc for svc in services}
    indegree = {svc["service_id"]: 0 for svc in services}
    children = {svc["service_id"]: [] for svc in services}
    for svc in services:
        parent_id = svc.get("inherits_from")
        if parent_id:
            indegree[svc["service_id"]] += 1
            children[parent_id].append(svc["service_id"])

    queue = sorted([sid for sid, deg in indegree.items() if deg == 0])
    ordered_ids = []
    while queue:
        current = queue.pop(0)
        ordered_ids.append(current)
        for child_id in sorted(children[current]):
            indegree[child_id] -= 1
            if indegree[child_id] == 0:
                queue.append(child_id)

    if len(ordered_ids) != len(services):
        raise ValueError("inheritance cycle detected")
    return [by_id[sid] for sid in ordered_ids]


def migrate():
    policy = load_json(DATA_DIR / "migration_policy.json")
    schema_notes = load_json(DATA_DIR / "schema_notes.json")
    examples = load_json(DATA_DIR / "worked_examples.json")
    services = [normalize_source(load_json(path), schema_notes, policy) for path in sorted(SERVICES_DIR.glob("*.json"))]
    ordered_services = topological_order(services)

    migrated_by_id = {}
    runtime_warnings = []
    swapped_scaling = []
    removed_legacy_deps = []
    resolved_aliases = []
    inheritance_used = []
    grace_period = []
    coerced_stale = []
    deprecated_count = 0

    for service in ordered_services:
        service_id = service["service_id"]
        parent_migrated = None
        if service.get("inherits_from"):
            inheritance_used.append(service_id)
            parent_migrated = migrated_by_id[service["inherits_from"]]

        if service["stale_coerced"]:
            coerced_stale.append(service_id)

        runtime = service["runtime"]
        migrated_runtime = policy["runtime_map"].get(runtime, runtime)
        if runtime not in policy["runtime_map"]:
            runtime_warnings.append(service_id)

        entrypoint = normalize_entrypoint(service["start_cmd"], examples)
        env = build_env(service, parent_migrated, policy, schema_notes)

        parent_scaling = parent_migrated["scaling"] if parent_migrated else None
        scaling = resolve_scaling(
            service["autoscale"],
            policy,
            swapped_scaling,
            service_id,
            parent_scaling=parent_scaling if service["autoscale"] is None else None,
        )

        dependencies, removed_legacy = clean_dependencies(
            service_id,
            service["dependencies"],
            policy,
            resolved_aliases,
            service["flags"],
        )
        if removed_legacy:
            removed_legacy_deps.append(service_id)

        dep_cfg = policy["deprecation"]
        grace_flag = dep_cfg.get("grace_flag")
        stale_deprecated = service["last_deploy_days_ago"] > policy["stale_deploy_days"]
        if grace_flag and grace_flag in service["flags"] and stale_deprecated:
            grace_period.append(service_id)
            stale_deprecated = False

        deprecated = service["status"] in dep_cfg["terminal_statuses"] or stale_deprecated
        if deprecated:
            deprecated_count += 1

        migrated = {
            "service_id": service_id,
            "runtime": migrated_runtime,
            "entrypoint": entrypoint,
            "env": env,
            "scaling": scaling,
            "dependencies": dependencies,
            "deprecated": deprecated,
        }
        migrated_by_id[service_id] = migrated

    migrated = sorted(migrated_by_id.values(), key=lambda item: item["service_id"])
    report = {
        "total_services": len(migrated),
        "deprecated_services": deprecated_count,
        "services_with_runtime_warnings": sorted(runtime_warnings),
        "services_with_swapped_scaling": sorted(swapped_scaling),
        "services_with_removed_legacy_deps": sorted(removed_legacy_deps),
        "services_with_resolved_aliases": sorted(set(resolved_aliases)),
        "services_with_inheritance": sorted(inheritance_used),
        "services_with_grace_period": sorted(grace_period),
        "services_with_coerced_stale_days": sorted(coerced_stale),
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    migrated_path = OUTPUT_DIR / "migrated_services.json"
    report_path = OUTPUT_DIR / "migration_report.json"
    migrated_path.write_text(json.dumps(migrated, indent=2, sort_keys=True) + "\n")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    migrate()

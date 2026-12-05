"""Shadow-only comparison of declared CI obligation inputs.

This is an invalidation primitive, not evidence authentication or admission.
Use the existing ci_plan policy graph. A trusted consumer must independently
establish complete input inventories and capture identities; this routine
never authorizes skipping, even when every declared input matches.
"""
import re

SHA256 = re.compile(r"[0-9a-f]{64}\Z")
CONTEXT = frozenset({"context:policy", "context:executor", "context:toolchain",
                     "context:host", "context:environment", "context:authority",
                     "context:external"})


def compare_inputs(nodes, inventory, before, after):
    """Compare complete declared input sets and propagate dependency drift.

    nodes: existing policy obligation mapping (group, needs).
    inventory: independently maintained obligation -> input identifier list.
    before/after: obligation -> input identifier -> SHA-256 identity.
    Results are advisory only. Missing/unknown data is never unchanged.
    """
    def hold(reason):
        return {"schema_version": 1, "mode": "shadow", "qualified": False,
                "may_suppress": False, "status": "HOLD", "reason": reason,
                "obligations": {}}

    if (not isinstance(nodes, dict) or not nodes or len(nodes) > 64
            or not all(isinstance(n, str) and n for n in nodes)
            or any(not isinstance(x, dict) or set(x) != set(nodes)
                   for x in (inventory, before, after))):
        return hold("incomplete obligation inventory")
    for name, cfg in nodes.items():
        keys = inventory[name]
        if (not isinstance(cfg, dict) or set(cfg) != {"group", "needs"}
                or not isinstance(cfg["group"], str) or not cfg["group"]
                or not isinstance(cfg["needs"], list)
                or any(not isinstance(n, str) or n not in nodes for n in cfg["needs"])
                or len(set(cfg["needs"])) != len(cfg["needs"])
                or not isinstance(keys, list) or len(keys) > 2000
                or not all(isinstance(k, str) and k for k in keys)
                or len(set(keys)) != len(keys) or not CONTEXT.issubset(keys)):
            return hold("invalid dependency or input inventory: " + name)
        for manifest in (before, after):
            values = manifest[name]
            if (not isinstance(values, dict) or set(values) != set(keys)
                    or any(not isinstance(v, str) or SHA256.fullmatch(v) is None
                           for v in values.values())):
                return hold("missing, unexpected or invalid identity: " + name)

    results, visiting = {}, set()

    def visit(name):
        if name in visiting:
            raise ValueError("dependency cycle")
        if name in results:
            return
        visiting.add(name)
        for dep in nodes[name]["needs"]:
            visit(dep)
        changed = sorted(k for k in inventory[name] if before[name][k] != after[name][k])
        affected = sorted(dep for dep in nodes[name]["needs"]
                          if results[dep]["decision"] != "UNCHANGED_DECLARED")
        results[name] = {"decision": "EXECUTE" if changed or affected else "UNCHANGED_DECLARED",
                         "changed_inputs": changed, "affected_dependencies": affected}
        visiting.remove(name)

    try:
        for name in sorted(nodes):
            visit(name)
    except ValueError:
        return hold("dependency cycle")
    return {"schema_version": 1, "mode": "shadow", "qualified": False,
            "may_suppress": False, "status": "COMPARED", "obligations": results}

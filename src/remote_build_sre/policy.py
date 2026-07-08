from __future__ import annotations


REQUIRED_RUNTIME_CONTROLS = {
    "readiness_probe",
    "liveness_probe",
    "network_policy",
    "pod_disruption_budget",
    "service_account",
    "non_root_user",
}

REQUIRED_TERRAFORM_CONTROLS = {
    "remote_state_encrypted",
    "kms_encryption",
    "private_subnets",
    "oidc_workload_identity",
    "managed_database_backups",
}

REQUIRED_CI_GATES = {
    "unit_tests",
    "policy_score",
    "terraform_plan",
    "container_scan",
    "secret_scan",
    "rollback_plan",
}

REQUIRED_AI_GUARDRAILS = {
    "human_review",
    "test_evidence",
    "secret_scan",
    "rollback_plan",
    "prompt_diff_summary",
}


def review_plan(plan: dict) -> dict:
    checks = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": passed, "detail": detail})

    slo = plan["slo"]
    add("availability_slo", slo["availability_percent"] >= 99.9, "Availability SLO must be at least 99.9%.")
    add("latency_slo", slo["p95_latency_ms"] <= 500, "p95 latency target should stay below 500 ms.")
    add("queue_freshness", slo["queue_freshness_minutes"] <= 10, "Async work should remain fresh within 10 minutes.")
    add("error_budget_policy", bool(slo["error_budget_policy"]), "Error-budget policy must exist.")

    for workload in plan["workloads"]:
        controls = workload["runtime_controls"]
        missing_runtime = sorted(name for name in REQUIRED_RUNTIME_CONTROLS if not controls.get(name))
        add(f"{workload['name']}_replicas", workload["replicas"] >= 2, "Each production workload needs at least two replicas.")
        add(f"{workload['name']}_autoscaling", workload["hpa"]["max_replicas"] > workload["replicas"], "HPA must scale beyond the steady-state replica count.")
        add(f"{workload['name']}_runtime_controls", not missing_runtime, f"Missing runtime controls: {', '.join(missing_runtime) or 'none'}.")

    terraform = plan["terraform_controls"]
    missing_terraform = sorted(name for name in REQUIRED_TERRAFORM_CONTROLS if not terraform.get(name))
    add("terraform_controls", not missing_terraform, f"Missing Terraform controls: {', '.join(missing_terraform) or 'none'}.")
    add("log_retention", terraform.get("central_log_retention_days", 0) >= 30, "Central logs should be retained for at least 30 days.")

    observability = set(plan["observability"])
    add("observability_stack", {"opentelemetry", "prometheus", "grafana"}.issubset(observability), "OpenTelemetry, Prometheus, and Grafana are required.")
    add("ci_gates", REQUIRED_CI_GATES.issubset(plan["ci_gates"]), "CI must include test, scan, plan, policy, and rollback gates.")
    add("ai_guardrails", REQUIRED_AI_GUARDRAILS.issubset(plan["ai_assisted_change_guardrails"]), "AI-assisted changes need review, evidence, secret scan, rollback, and prompt summary.")
    add("cost_controls", {"rightsizing_review", "autoscaling", "cost_owner_tag", "budget_alarm"}.issubset(plan["cost_controls"]), "Cost controls should cover ownership, alarms, autoscaling, and rightsizing.")
    add("incident_response", bool(plan["incident_response"].get("runbook_owner")) and bool(plan["incident_response"].get("postmortem_required")), "Incident process needs an owner and postmortem rule.")

    passed = sum(1 for check in checks if check["passed"])
    score = round((passed / len(checks)) * 100)
    return {"score": score, "checks": checks, "passed": passed, "total": len(checks)}

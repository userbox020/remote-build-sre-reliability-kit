from pathlib import Path

from remote_build_sre.emitters import emit_kubernetes, emit_prometheus_rules, emit_runbook
from remote_build_sre.models import load_spec
from remote_build_sre.planner import build_plan
from remote_build_sre.policy import review_plan


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "remote_build_service.json"


def test_example_scores_100() -> None:
    plan = build_plan(load_spec(EXAMPLE))
    report = review_plan(plan)
    assert report["score"] == 100
    assert report["passed"] == report["total"]


def test_kubernetes_contains_sre_runtime_controls() -> None:
    plan = build_plan(load_spec(EXAMPLE))
    manifest = emit_kubernetes(plan)
    assert "HorizontalPodAutoscaler" in manifest
    assert "PodDisruptionBudget" in manifest
    assert "NetworkPolicy" in manifest
    assert "readinessProbe" in manifest
    assert "runAsNonRoot: true" in manifest
    assert "          resources:\n            requests:\n              cpu:" in manifest


def test_prometheus_rules_cover_core_slos() -> None:
    plan = build_plan(load_spec(EXAMPLE))
    rules = emit_prometheus_rules(plan)
    assert "RemoteBuildAvailabilityBudgetBurn" in rules
    assert "RemoteBuildP95LatencyHigh" in rules
    assert "RemoteBuildQueueFreshnessStale" in rules


def test_ai_guardrails_are_policy_requirements() -> None:
    plan = build_plan(load_spec(EXAMPLE))
    plan["ai_assisted_change_guardrails"] = ["human_review"]
    report = review_plan(plan)
    assert report["score"] < 100
    assert any(check["name"] == "ai_guardrails" and not check["passed"] for check in report["checks"])


def test_runbook_mentions_remote_build_failure_modes() -> None:
    plan = build_plan(load_spec(EXAMPLE))
    runbook = emit_runbook(plan)
    assert "MCP gateway" in runbook
    assert "compliance-worker" in runbook
    assert "feature flag" in runbook

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Workload:
    name: str
    replicas: int
    max_replicas: int
    public: bool
    criticality: str
    cpu_request: str
    memory_request: str


@dataclass(frozen=True)
class ServiceSpec:
    service_name: str
    environment: str
    cloud: str
    region: str
    tenant_model: str
    data_classification: str
    availability_slo: float
    p95_latency_ms: int
    queue_freshness_minutes: int
    workloads: tuple[Workload, ...]
    runtime_controls: dict[str, bool]
    terraform_controls: dict[str, Any]
    observability: tuple[str, ...]
    ci_gates: tuple[str, ...]
    ai_assisted_change_guardrails: tuple[str, ...]
    cost_controls: tuple[str, ...]
    incident_response: dict[str, Any]


def load_spec(path: str | Path) -> ServiceSpec:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    workloads = tuple(Workload(**item) for item in raw["workloads"])
    return ServiceSpec(
        service_name=raw["service_name"],
        environment=raw["environment"],
        cloud=raw["cloud"],
        region=raw["region"],
        tenant_model=raw["tenant_model"],
        data_classification=raw["data_classification"],
        availability_slo=float(raw["availability_slo"]),
        p95_latency_ms=int(raw["p95_latency_ms"]),
        queue_freshness_minutes=int(raw["queue_freshness_minutes"]),
        workloads=workloads,
        runtime_controls=dict(raw["runtime_controls"]),
        terraform_controls=dict(raw["terraform_controls"]),
        observability=tuple(raw["observability"]),
        ci_gates=tuple(raw["ci_gates"]),
        ai_assisted_change_guardrails=tuple(raw["ai_assisted_change_guardrails"]),
        cost_controls=tuple(raw["cost_controls"]),
        incident_response=dict(raw["incident_response"]),
    )

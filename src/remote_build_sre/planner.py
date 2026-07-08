from __future__ import annotations

from .models import ServiceSpec


def build_plan(spec: ServiceSpec) -> dict:
    workload_plans = []
    for workload in spec.workloads:
        workload_plans.append(
            {
                "name": workload.name,
                "criticality": workload.criticality,
                "replicas": workload.replicas,
                "hpa": {
                    "min_replicas": workload.replicas,
                    "max_replicas": workload.max_replicas,
                    "cpu_target_percent": 65,
                },
                "resources": {
                    "requests": {
                        "cpu": workload.cpu_request,
                        "memory": workload.memory_request,
                    }
                },
                "edge_exposure": "public-ingress" if workload.public else "cluster-internal",
                "runtime_controls": spec.runtime_controls,
            }
        )

    return {
        "service_name": spec.service_name,
        "environment": spec.environment,
        "cloud": spec.cloud,
        "region": spec.region,
        "tenant_model": spec.tenant_model,
        "data_classification": spec.data_classification,
        "workloads": workload_plans,
        "slo": {
            "availability_percent": spec.availability_slo,
            "p95_latency_ms": spec.p95_latency_ms,
            "queue_freshness_minutes": spec.queue_freshness_minutes,
            "error_budget_policy": bool(spec.incident_response.get("error_budget_policy")),
        },
        "terraform_controls": spec.terraform_controls,
        "observability": list(spec.observability),
        "ci_gates": list(spec.ci_gates),
        "ai_assisted_change_guardrails": list(spec.ai_assisted_change_guardrails),
        "cost_controls": list(spec.cost_controls),
        "incident_response": spec.incident_response,
    }

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Sequence, Tuple

from ai.drugs.drug_database import DRUG_INTERACTIONS


def _canonical_drug_name(value: str) -> str:
    return value.lower().strip().replace(" ", "_").replace("-", "_")


def build_drug_knowledge_graph(interactions: Sequence[object] | None = None) -> Dict[str, Dict[str, float]]:
    """Create an adjacency map representing clinically relevant drug interaction edges."""
    source = list(interactions) if interactions is not None else list(DRUG_INTERACTIONS)
    graph: Dict[str, Dict[str, float]] = defaultdict(dict)
    severity_weight = {
        "contraindicated": 1.0,
        "major": 0.85,
        "moderate": 0.6,
        "minor": 0.3,
        "unknown": 0.15,
    }

    for interaction in source:
        left = _canonical_drug_name(getattr(interaction, "drug_a", str(interaction).split("->")[0]))
        right = _canonical_drug_name(getattr(interaction, "drug_b", str(interaction).split("->")[1] if "->" in str(interaction) else ""))
        severity_obj = getattr(interaction, "severity", "unknown")
        severity_name = str(getattr(severity_obj, "value", severity_obj)).lower()
        weight = severity_weight.get(severity_name, 0.15)
        graph[left][right] = max(graph[left].get(right, 0.0), weight)
        graph[right][left] = max(graph[right].get(left, 0.0), weight)

    return {key: dict(value) for key, value in graph.items()}


def graph_risk_features(target_drug: str, co_prescribed: Iterable[str], graph: Dict[str, Dict[str, float]] | None = None) -> Dict[str, float]:
    """Return explicit graph-based DDI features for a target medication and co-medications."""
    canonical_graph = graph or build_drug_knowledge_graph()
    target = _canonical_drug_name(target_drug)
    co_meds = [_canonical_drug_name(str(item)) for item in co_prescribed if str(item).strip()]
    neighbors = canonical_graph.get(target, {})
    degree = float(len(neighbors))
    max_neighbor_weight = max(neighbors.values(), default=0.0)
    interaction_strength = 0.0
    for med in co_meds:
        interaction_strength = max(interaction_strength, neighbors.get(med, 0.0))
        for adjacent, weight in canonical_graph.get(med, {}).items():
            if adjacent == target:
                interaction_strength = max(interaction_strength, weight)
            else:
                interaction_strength = max(interaction_strength, weight * 0.35)

    return {
        "graph_degree": degree,
        "graph_neighbor_weight": max_neighbor_weight,
        "graph_path_strength": interaction_strength,
        "graph_centrality": degree / max(1.0, len(canonical_graph)),
    }


def explain_graph_context(target_drug: str, co_prescribed: Iterable[str], graph: Dict[str, Dict[str, float]] | None = None) -> Dict[str, object]:
    """Create clinician-facing graph explanation for a target medication and its co-medication network."""
    canonical_graph = graph or build_drug_knowledge_graph()
    target = _canonical_drug_name(target_drug)
    co_meds = [_canonical_drug_name(str(item)) for item in co_prescribed if str(item).strip()]
    neighbors = canonical_graph.get(target, {})
    direct_edges = []
    for med in co_meds:
        weight = neighbors.get(med, 0.0)
        if weight > 0:
            direct_edges.append({
                "co_prescribed": med.replace("_", " ").title(),
                "direct_edge_weight": weight,
                "relationship": "Direct drug-drug interaction edge",
            })

    interaction_strength = max((neighbors.get(med, 0.0) for med in co_meds), default=0.0)
    degree = float(len(neighbors))
    max_neighbor_weight = max(neighbors.values(), default=0.0)
    path_strength = max(interaction_strength, max_neighbor_weight)
    if direct_edges:
        description = (
            f"{target.replace('_', ' ').title()} has {len(direct_edges)} direct graph edge(s) with co-prescribed medication(s), "
            f"with a maximum edge strength of {max_neighbor_weight:.2f}. This indicates a clinically relevant network link that should be reviewed before continuation."
        )
    elif degree:
        description = (
            f"{target.replace('_', ' ').title()} is connected to {degree} nearby medications in the interaction graph. "
            f"Although no direct edge with the current co-medication list is present, the broader medication network suggests an elevated pathway risk."
        )
    else:
        description = (
            f"{target.replace('_', ' ').title()} has no mapped interaction edges in the local knowledge graph. "
            "Risk should rely on patient context, renal/hepatic factors, and clinician review."
        )

    return {
        "graph_degree": degree,
        "graph_neighbor_weight": max_neighbor_weight,
        "graph_path_strength": path_strength,
        "graph_centrality": degree / max(1.0, len(canonical_graph)),
        "direct_edges": direct_edges,
        "graph_explanation": description,
    }


__all__ = [
    "build_drug_knowledge_graph",
    "graph_risk_features",
    "explain_graph_context",
]

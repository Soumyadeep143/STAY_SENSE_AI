"""Deterministic trip budget engine.

The engine owns every number the product shows. It does no network calls, reads
no clock and never asks a language model to add, multiply or compare amounts:
the same request always returns the same plan.
"""
from .engine import (  # noqa: F401
    ENGINE_VERSION,
    BudgetError,
    Destination,
    classify,
    load_costs,
    plan_trip,
    plan_alternatives,
    cost_sources,
)

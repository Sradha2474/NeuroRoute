"""Decides whether to terminate or replan with a stronger pathway."""

from dataclasses import dataclass

from app.core.constants import TerminationReason
from app.core.exceptions import NotImplementedFeatureError
from app.engine.budget_manager import BudgetManager
from app.schemas.execution import VerificationReport
from app.schemas.workflow import WorkflowGraph


@dataclass(frozen=True)
class EscalationDecision:
    escalate: bool
    termination_reason: TerminationReason | None
    next_graph: WorkflowGraph | None = None


def decide(
    graph: WorkflowGraph, report: VerificationReport, budget: BudgetManager, attempts: int
) -> EscalationDecision:
    """TODO(Phase 4): new graph revision (never a back-edge), bounded by attempts/budget."""
    raise NotImplementedFeatureError("Escalation engine", phase=4)

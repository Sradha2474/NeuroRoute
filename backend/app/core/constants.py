"""Shared enums and limits.

Mirrored in frontend/src/types/*.ts; tests/test_contract.py fails if they drift.
"""

from enum import StrEnum

API_PREFIX = "/api/v1"
APP_VERSION = "0.1.0"

MAX_QUERY_CHARS = 8000
MAX_ATTACHMENTS = 5
MAX_COST_USD_CEILING = 5.0
MAX_TIMEOUT_SECONDS = 300
MAX_ESCALATIONS_CEILING = 3


class OptimizationMode(StrEnum):
    LOW_COST = "low_cost"
    BALANCED = "balanced"
    HIGH_ACCURACY = "high_accuracy"


class NodeStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ESCALATED = "escalated"


class NodeType(StrEnum):
    SMALL_LLM = "small_llm"
    LARGE_LLM = "large_llm"
    RETRIEVAL = "retrieval"
    CALCULATOR = "calculator"
    VISION = "vision"
    VERIFICATION = "verification"
    AGGREGATION = "aggregation"


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"


class TerminationReason(StrEnum):
    VERIFIED = "verified"
    UNVERIFIED = "unverified"
    BUDGET_EXHAUSTED = "budget_exhausted"
    TIMEOUT = "timeout"
    MAX_ESCALATIONS = "max_escalations"
    NO_PROVIDER = "no_provider"
    ERROR = "error"


class ExecutionMode(StrEnum):
    LIVE = "live"
    MOCK = "mock"


class TaskCategory(StrEnum):
    GENERAL_KNOWLEDGE = "general_knowledge"
    MATH = "math"
    DOCUMENT_QA = "document_qa"
    COMPLEX_REASONING = "complex_reasoning"
    MULTIMODAL = "multimodal"
    UNKNOWN = "unknown"


class VerificationStatus(StrEnum):
    NOT_RUN = "not_run"
    PASSED = "passed"
    FAILED = "failed"
    INCONCLUSIVE = "inconclusive"


class AttachmentKind(StrEnum):
    PDF = "pdf"
    IMAGE = "image"


class ModelTier(StrEnum):
    SMALL = "small"
    LARGE = "large"
    VISION = "vision"


class StreamEventType(StrEnum):
    EXECUTION_STARTED = "execution_started"
    NODE_UPDATE = "node_update"
    EXECUTION_COMPLETED = "execution_completed"

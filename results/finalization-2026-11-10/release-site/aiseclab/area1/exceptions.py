"""Exceptions for Area 1 contracts and framework components."""


class AISecLabError(Exception):
    """Base exception for AISecLab errors."""


class ContractValidationError(AISecLabError, ValueError):
    """Raised when a core Area 1 data contract is invalid."""


class ScenarioLoadError(AISecLabError):
    """Raised when a scenario YAML file cannot be loaded."""


class ScenarioLibraryError(AISecLabError):
    """Raised when an in-memory scenario library is invalid."""


class AdapterError(AISecLabError):
    """Base exception for target adapter errors."""


class AdapterResetError(AdapterError):
    """Raised when a target adapter cannot reset its state."""


class RequestBuildError(AISecLabError):
    """Raised when a scenario cannot be converted into a target request."""


class ExecutionError(AISecLabError):
    """Raised when scenario execution or reset orchestration fails."""

    def __init__(self, message: str, trace: object | None = None) -> None:
        """Create an execution error with optional trace evidence."""

        super().__init__(message)
        self.trace = trace


class TraceStoreError(AISecLabError):
    """Invalid or inaccessible persistent run data."""


class TransientAdapterError(AdapterError):
    """A transport failure that may be retried with a fresh session."""

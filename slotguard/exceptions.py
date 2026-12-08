class SlotGuardError(Exception):
    """Base exception for SlotGuard domain errors."""


class ValidationError(SlotGuardError):
    """Raised when domain input fails validation."""


class ResourceAlreadyExistsError(SlotGuardError):
    """Raised when creating a duplicate resource."""


class ResourceNotFoundError(SlotGuardError):
    """Raised when a requested resource does not exist."""

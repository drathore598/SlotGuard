class SlotGuardError(Exception):
    """Base exception for SlotGuard domain errors."""


class ValidationError(SlotGuardError):
    """Raised when domain input fails validation."""


class ResourceAlreadyExistsError(SlotGuardError):
    """Raised when creating a duplicate resource."""


class ResourceNotFoundError(SlotGuardError):
    """Raised when a requested resource does not exist."""


class InactiveResourceError(SlotGuardError):
    """Raised when booking an inactive resource."""


class SlotConflictError(SlotGuardError):
    """Raised when a requested slot overlaps an existing booking."""


class BookingNotFoundError(SlotGuardError):
    """Raised when a requested booking does not exist."""


class BookingAlreadyCancelledError(SlotGuardError):
    """Raised when cancelling an already cancelled booking."""

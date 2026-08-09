class DomainError(Exception):
    """Base class for errors the API layer knows how to translate to HTTP."""


class NotFoundError(DomainError):
    def __init__(self, message: str = "Not found"):
        self.message = message
        super().__init__(message)


class StaleWriteError(DomainError):
    """Problem 1: the caller acted on a version that's no longer current."""

    def __init__(self, current: dict, message: str = "This appointment changed since you last viewed it"):
        self.current = current
        self.message = message
        super().__init__(message)


class InvalidStateError(DomainError):
    """State pattern: the requested transition isn't allowed from the current status."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class SlotConflictError(DomainError):
    """Problem 4: the provider already has a confirmed appointment for this slot."""

    def __init__(self, message: str = "This slot was just confirmed for another request"):
        self.message = message
        super().__init__(message)

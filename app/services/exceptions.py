class LibraryError(Exception):
    """Base class for errors the user should see as a friendly message."""


class NotFoundError(LibraryError):
    """The requested book, member or loan does not exist."""


class ValidationError(LibraryError):
    """The submitted form data is invalid."""


class BusinessRuleError(LibraryError):
    """The action breaks a library rule (e.g. no copies left, loan limit reached)."""

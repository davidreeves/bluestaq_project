"""Everything that can go wrong, in business terms. The API layer maps these to HTTP."""


class DomainError(Exception):
    """Base class. The message is safe to show to the caller."""


class InvalidToken(DomainError):
    """The caller could not be authenticated."""


class IdentityProviderUnavailable(DomainError):
    """Tokens cannot be checked right now."""


class IdentityRejected(DomainError):
    """The token is genuine, but cannot be matched to a user."""


class NotFound(DomainError):
    """It does not exist, or the caller may not know that it does."""


class Forbidden(DomainError):
    """The caller can see it, but may not do this to it."""


class VersionConflict(DomainError):
    """The note changed since the caller last read it."""


class Conflict(DomainError):
    """The request contradicts the current state."""


class DuplicateUser(Conflict):
    pass


class AlreadyMember(Conflict):
    pass


class LastAdmin(Conflict):
    pass


class MembershipIsAutomatic(Conflict):
    pass

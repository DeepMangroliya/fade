"""Scaffold's exceptions; tools and services raise these instead of inventing their own."""


class ScaffoldError(Exception):
    """Base class for expected failures."""


class NotAllowedError(ScaffoldError):
    """The caller's scope does not cover this resource."""


class NotFoundError(ScaffoldError):
    """A requested record does not exist."""


class BackendError(ScaffoldError):
    """An external service failed; the turn degrades or reports it."""


class SqlPolicyError(ScaffoldError):
    """Generated SQL broke a safety rule; the model is asked to fix it."""


class IngestionError(ScaffoldError):
    """A file could not be read or indexed."""


class InvalidTransitionError(ScaffoldError):
    """A knowledge card or outreach draft was moved to a state it cannot reach from its current one."""

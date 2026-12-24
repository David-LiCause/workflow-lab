"""Backend errors. Internal: the entry point records them in ``failures`` and tries the next
backend, so callers never see them."""


class BackendError(Exception):
    """A backend failed to fetch a page (network error, blocked, timeout, ...)."""


class BackendUnavailable(BackendError):
    """A backend can't be used (e.g. missing credentials)."""

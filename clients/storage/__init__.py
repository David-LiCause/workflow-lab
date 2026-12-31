"""File storage behind one interface: local paths and ``s3://`` now, ``gs://`` later.

See ``SPEC.md`` for the rules.
"""

from clients.storage.storage import MissingSettingsError, PathEscapesRootError, Storage

__all__ = ["MissingSettingsError", "PathEscapesRootError", "Storage"]

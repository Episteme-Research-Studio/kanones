"""The one exception Terminus raises for problems in what it was given."""

from __future__ import annotations


class InputError(ValueError):
    """A problem in the user's input, named precisely: the file, row, column or setting.

    A date that cannot be read is not an error: it gets the status ``unreadable``.
    This exception is for things the caller must fix, such as an unknown setting,
    a missing column or overlapping time slices.
    """

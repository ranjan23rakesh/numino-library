def escape_like(value: str) -> str:
    """Escape SQL LIKE/ILIKE wildcard characters in user input.

    Backslash-escapes ``%``, ``_``, and ``\\`` so they are treated as
    literals when used with ``ILIKE ... ESCAPE '\\'``.
    """
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

"""A tiny retry-budget contract; deliberately missing exactly-one-over coverage."""


def remaining_attempts(used: int, total: int) -> int:
    if used < 0:
        raise ValueError("used must be nonnegative")
    available = total - used
    if available < 0:
        return 0
    return available

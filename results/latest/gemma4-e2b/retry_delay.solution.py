def retry_delay(attempt: int, base_ms: int, cap_ms: int) -> int:
    """
    Calculates a retry delay in milliseconds.

    The delay is base_ms * 2**(attempt - 1), but never greater than cap_ms.

    Args:
        attempt: The 1-based attempt number.
        base_ms: The base delay in milliseconds.
        cap_ms: The maximum allowed delay in milliseconds.

    Returns:
        The calculated delay in milliseconds.

    Raises:
        ValueError: If attempt is less than 1.
    """
    if attempt < 1:
        raise ValueError("attempt must be 1-based (attempt >= 1)")

    # Calculate the base delay: base_ms * 2**(attempt - 1)
    # Since attempt >= 1, attempt - 1 >= 0, so 2**(attempt - 1) is well-defined.
    delay = base_ms * (2 ** (attempt - 1))

    # Ensure the delay never exceeds cap_ms
    return min(delay, cap_ms)

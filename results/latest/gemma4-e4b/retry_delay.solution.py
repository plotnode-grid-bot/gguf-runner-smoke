def retry_delay(attempt: int, base_ms: int, cap_ms: int) -> int:
    """
    Calculates the retry delay based on the attempt number, base delay, and maximum cap.

    Args:
        attempt: The 1-based attempt number.
        base_ms: The base delay in milliseconds.
        cap_ms: The maximum allowed delay in milliseconds.

    Returns:
        The calculated delay in milliseconds, capped at cap_ms.

    Raises:
        ValueError: If attempt is less than 1.
    """
    if attempt < 1:
        raise ValueError("Attempt must be 1 or greater.")

    # Calculate base_ms * 2**(attempt - 1)
    calculated_delay = base_ms * (2 ** (attempt - 1))

    # Return the minimum of the calculated delay and the cap
    return min(calculated_delay, cap_ms)

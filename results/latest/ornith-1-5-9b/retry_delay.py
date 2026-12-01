def retry_delay(attempt, base_ms, cap_ms):
    if attempt < 1:
        raise ValueError("attempt must be >= 1")
    return min(base_ms * 2 ** (attempt - 1), cap_ms)

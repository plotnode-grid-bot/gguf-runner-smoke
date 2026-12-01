def retry_delay(attempt, base_ms, cap_ms):
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise ValueError("attempt must be an integer >= 1")
    delay = base_ms * (2 ** (attempt - 1))
    if delay > cap_ms:
        return cap_ms
    return delay

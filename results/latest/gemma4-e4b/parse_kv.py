def parse_kv(text):
    """
    Parse a comma-separated string of key=value pairs into a dict of strings.
    """
    if not text:
        return {}

    result = {}
    segments = [s.strip() for s in text.split(',')]

    for segment in segments:
        if not segment:
            continue

        # Split on the first "=" only
        parts = segment.split('=', 1)

        if len(parts) == 2:
            key = parts[0].strip()
            value = parts[1].strip()

            # Skip if key is empty
            if key:
                # If a key appears twice, the last value wins (standard dict assignment handles this)
                result[key] = value
        # Skip segments with no "=" or empty segments (already handled by initial check, but good for robustness)

    return result

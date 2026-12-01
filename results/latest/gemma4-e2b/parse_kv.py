def parse_kv(text: str) -> dict[str, str]:
    """
    Parse a comma-separated string of key=value pairs into a dict of strings.

    Args:
        text: The input string, e.g., "a=1, b=two, eq=a=b".

    Returns:
        A dictionary of key-value pairs.
    """
    if not text:
        return {}

    result = {}
    segments = text.split(',')

    for segment in segments:
        # Strip whitespace around the segment
        trimmed_segment = segment.strip()
        if not trimmed_segment:
            continue

        # Split each segment on the first "=" only
        try:
            key, value = trimmed_segment.split('=', 1)
        except ValueError:
            # Skip segments with no "="
            continue

        # Strip whitespace around keys and values
        key = key.strip()
        value = value.strip()

        # Skip segments whose key is empty
        if not key:
            continue

        # If a key appears twice, the last value wins
        result[key] = value

    return result

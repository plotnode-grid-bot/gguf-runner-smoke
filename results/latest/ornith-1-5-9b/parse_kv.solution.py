def parse_kv(text):
    result = {}
    if not text:
        return result
    for segment in text.split(","):
        segment = segment.strip()
        if not segment:
            continue
        if "=" not in segment:
            continue
        key, value = segment.split("=", 1)
        key = key.strip()
        if not key:
            continue
        result[key] = value.strip()
    return result

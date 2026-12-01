def parse_kv(text):
    result = {}
    pairs = [pair.strip() for pair in text.split(",") if "=" in pair and pair.strip()]
    for pair in pairs:
        key, value = [segment.strip() for segment in pair.split("=", 1)]
        if key and value:
            result[key] = value
    return result

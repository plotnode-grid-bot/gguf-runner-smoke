def parse_kv(text):
    result = {}
    pairs = [s.strip() for s in text.split(',') if s.strip()]
    for pair in pairs:
        if '=' in pair:
            key, value = pair.split('=', 1)
            key, value = key.strip(), value.strip()
            if key:
                result[key] = value
    return result

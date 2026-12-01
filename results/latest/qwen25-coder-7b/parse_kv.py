def parse_kv(text):
    result = {}
    if not text:
        return result
    
    segments = [segment.strip() for segment in text.split(',')]
    for segment in segments:
        if '=' in segment:
            key, value = segment.split('=', 1)
            key = key.strip()
            value = value.strip()
            if key:
                result[key] = value
    
    return result

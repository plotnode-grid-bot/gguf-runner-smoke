def parse_kv(text):
    result = {}
    if not text:
        return result
    
    segments = text.split(',')
    for segment in segments:
        segment = segment.strip()
        if not segment:
            continue
        
        if '=' not in segment:
            continue
        
        key, value = segment.split('=', 1)
        key = key.strip()
        value = value.strip()
        
        if not key:
            continue
        
        result[key] = value
    
    return result

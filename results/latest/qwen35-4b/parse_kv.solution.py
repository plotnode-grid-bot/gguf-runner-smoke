def parse_kv(text: str) -> dict:
    result: dict[str, str] = {}
    if not text:
        return result
    
    segments = text.split(',')
    for segment in segments:
        segment = segment.strip()
        if not segment:
            continue
        
        if '=' not in segment:
            continue
        
        idx = segment.index('=')
        key = segment[:idx].strip()
        value = segment[idx+1:].strip()
        
        if not key:
            continue
        
        result[key] = value
    
    return result

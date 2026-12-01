def parse_kv(text):
    result = {}
    if not text:
        return result
    segments = text.split(',')
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        if '=' not in seg:
            continue
        # split on first '=' only
        parts = seg.split('=', 1)
        key = parts[0].strip()
        val = parts[1].strip() if len(parts) > 1 else ''
        if not key:
            continue
        result[key] = val
    return result

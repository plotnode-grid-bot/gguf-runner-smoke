def clamp_span(values, low, high):
    if low > high:
        low, high = high, low
    return [low if v < low else high if v > high else v for v in values]

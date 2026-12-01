def clamp_span(values, low, high):
    if low > high:
        low, high = high, low
    return [low if x < low else high if x > high else x for x in values]

def clamp_span(values, low, high):
    if low > high:
        low, high = high, low
    
    return [max(low, min(high, value)) for value in values]

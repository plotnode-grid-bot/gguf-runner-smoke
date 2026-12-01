def clamp_span(values, low, high):
    if low > high:
        low, high = high, low
    out = []
    for value in values:
        if value < low:
            out.append(low)
        elif value > high:
            out.append(high)
        else:
            out.append(value)
    return out

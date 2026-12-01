def clamp_span(values, low, high):
    """
    Clamps each number in the values list to be within the range [low, high].

    If low > high, they are swapped before clamping.
    Returns a new list.
    """
    if low > high:
        low, high = high, low

    clamped_values = []
    for value in values:
        if value < low:
            clamped_values.append(low)
        elif value > high:
            clamped_values.append(high)
        else:
            clamped_values.append(value)
    return clamped_values

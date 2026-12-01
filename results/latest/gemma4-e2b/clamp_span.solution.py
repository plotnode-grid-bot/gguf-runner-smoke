def clamp_span(values, low, high):
    """
    Clamps a list of numbers within a specified range [low, high].

    Each number below low becomes low. Each number above high becomes high.
    Numbers inside the range stay. The range is inclusive.
    If low > high, they are swapped before clamping.

    Args:
        values (list[int or float]): The list of numbers to clamp.
        low (int or float): The lower bound of the range.
        high (int or float): The upper bound of the range.

    Returns:
        list[int or float]: A new list with the values clamped.
    """
    # Handle the case where low > high by swapping them
    if low > high:
        low, high = high, low

    result = []
    for value in values:
        if value < low:
            result.append(low)
        elif value > high:
            result.append(high)
        else:
            result.append(value)
    return result

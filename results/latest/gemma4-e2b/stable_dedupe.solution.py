def stable_dedupe(items):
    """
    Returns a new list with duplicates removed, keeping the first occurrence 
    of each item and preserving that order.

    Args:
        items: A list of hashable items.

    Returns:
        A new list with duplicates removed.
    """
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result

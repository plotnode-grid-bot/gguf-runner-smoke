def stable_dedupe(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result

Note: The function uses a set to track seen items for O(1) lookup, preserves order by iterating in the original order, and does not modify the input list. It works for hashable items as required.

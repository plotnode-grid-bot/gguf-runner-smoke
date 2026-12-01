def bracket_ok(s):
    stack = []
    mapping = {")": "(", "]": "[", "}": "{"}
    openers = set(["(", "[", "{"])
    closers = set([")", "]", "}"])

    for char in s:
        if char in openers:
            stack.append(char)
        elif char in closers:
            if not stack:
                return False  # Closer with no opener
            top_element = stack.pop()
            if mapping[char] != top_element:
                return False  # Mismatched pair
        # Ignore other characters

    return not stack  # True if no openers are left open

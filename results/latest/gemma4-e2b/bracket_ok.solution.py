def bracket_ok(s: str) -> bool:
    """
    Return True if every "(", "[", and "{" in s has a matching closer and the pairs are properly nested.
    Treat ")", "]", and "}" as closers. Ignore every other character. An empty string is True.
    A closer with no opener is False. An opener left open is False.
    """
    stack = []
    mapping = {")": "(", "]": "[", "}": "{"}
    openers = set(["(", "[", "{"])
    closers = set([")", "]", "}"])

    for char in s:
        if char in openers:
            stack.append(char)
        elif char in closers:
            if not stack:
                # Closer with no opener
                return False
            
            top_element = stack.pop()
            if mapping[char] != top_element:
                # Mismatched closer
                return False
        # Ignore every other character

    # After iterating through the string, the stack must be empty for all openers to have been matched
    return not stack

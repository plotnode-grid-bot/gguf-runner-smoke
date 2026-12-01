def bracket_ok(s: str) -> bool:
    stack = []
    openers = "([{"
    closers = ")]}"
    opener_to_closer = {')': '(', ']': '[', '}': '{'}
    
    for char in s:
        if char in openers:
            stack.append(char)
        elif char in closers:
            if not stack:
                return False
            last_opener = stack.pop()
            if opener_to_closer[char] != last_opener:
                return False
    
    return len(stack) == 0

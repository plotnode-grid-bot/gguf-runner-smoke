def bracket_ok(s):
    stack = []
    pairs = {'(': ')', '[': ']', '{': '}'}
    closers = {')', ']', '}'}
    
    for ch in s:
        if ch in pairs:
            stack.append(ch)
        elif ch in closers:
            if not stack:
                return False
            top = stack.pop()
            if pairs[top] != ch:
                return False
        # ignore other characters
    
    return len(stack) == 0

# Note: The function is defined as requested. No extra output or explanation.

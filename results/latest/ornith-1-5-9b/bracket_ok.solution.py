def bracket_ok(s):
    stack = []
    for ch in s:
        if ch == '(':
            stack.append(')')
        elif ch == '[':
            stack.append(']')
        elif ch == '{':
            stack.append('}')
        elif ch in (')', ']', '}'):
            if not stack or stack.pop() != ch:
                return False
    return not stack

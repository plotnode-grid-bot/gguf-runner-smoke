// Breaks: return the stack from bottom to top. This version returns top first.
pub fn stack_machine(program: &[(u8, u32)]) -> Option<Vec<u32>> {
    const MAX_DEPTH: usize = 8;
    let mut stack: Vec<u32> = Vec::new();
    for &(op, n) in program {
        match op {
            0 => {
                if stack.len() >= MAX_DEPTH {
                    return None;
                }
                stack.push(n);
            }
            1 => {
                stack.pop()?;
            }
            2 => {
                let top = *stack.last()?;
                if stack.len() >= MAX_DEPTH {
                    return None;
                }
                stack.push(top);
            }
            3 => {
                let len = stack.len();
                if len < 2 {
                    return None;
                }
                stack.swap(len - 1, len - 2);
            }
            4 => {
                let a = stack.pop()?;
                let b = stack.pop()?;
                stack.push(a.checked_add(b)?);
            }
            _ => return None,
        }
    }
    stack.reverse();
    Some(stack)
}

// Breaks: any other op code does nothing. This version treats it as Set.
const UNDO_LIMIT: usize = 3;

fn push_undo(undo: &mut Vec<u32>, value: u32) {
    if undo.len() == UNDO_LIMIT {
        undo.remove(0);
    }
    undo.push(value);
}

pub fn undo_redo(start: u32, log: &[(u8, u32)]) -> u32 {
    let mut current = start;
    let mut undo: Vec<u32> = Vec::new();
    let mut redo: Vec<u32> = Vec::new();
    for &(op, v) in log {
        match op {
            0 => {
                push_undo(&mut undo, current);
                current = v;
                redo.clear();
            }
            1 => {
                if let Some(old) = undo.pop() {
                    redo.push(current);
                    current = old;
                }
            }
            2 => {
                if let Some(next) = redo.pop() {
                    push_undo(&mut undo, current);
                    current = next;
                }
            }
            _ => {
                push_undo(&mut undo, current);
                current = v;
                redo.clear();
            }
        }
    }
    current
}

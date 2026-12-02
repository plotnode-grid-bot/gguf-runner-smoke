// Breaks: in right mode the padding goes on the left (this puts it on the right).
pub fn column_align(rows: &[Vec<String>], right: bool) -> Vec<String> {
    let columns = rows.iter().map(|r| r.len()).max().unwrap_or(0);
    let mut widths = vec![0usize; columns];
    for row in rows {
        for (j, cell) in row.iter().enumerate() {
            widths[j] = widths[j].max(cell.chars().count());
        }
    }
    let mut lines = Vec::new();
    for row in rows {
        let mut line = String::new();
        for (j, cell) in row.iter().enumerate() {
            if j > 0 {
                line.push_str("  ");
            }
            let pad = " ".repeat(widths[j] - cell.chars().count());
            if right {
                line.push_str(cell);
                line.push_str(&pad);
            } else {
                line.push_str(cell);
                if j + 1 < row.len() {
                    line.push_str(&pad);
                }
            }
        }
        lines.push(line);
    }
    lines
}

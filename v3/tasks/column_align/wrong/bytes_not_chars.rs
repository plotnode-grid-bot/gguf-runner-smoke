// Breaks: widths are counted in characters (this counts bytes).
pub fn column_align(rows: &[Vec<String>], right: bool) -> Vec<String> {
    let columns = rows.iter().map(|r| r.len()).max().unwrap_or(0);
    let mut widths = vec![0usize; columns];
    for row in rows {
        for (j, cell) in row.iter().enumerate() {
            widths[j] = widths[j].max(cell.len());
        }
    }
    let mut lines = Vec::new();
    for row in rows {
        let mut line = String::new();
        for (j, cell) in row.iter().enumerate() {
            if j > 0 {
                line.push_str("  ");
            }
            let pad = " ".repeat(widths[j] - cell.len());
            if right {
                line.push_str(&pad);
                line.push_str(cell);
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

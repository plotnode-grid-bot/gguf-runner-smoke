// Breaks: only spaces separate words. This version uses split_whitespace, so a tab or a carriage return also splits.
pub fn wrap_words(text: &str, width: usize) -> Option<Vec<String>> {
    if width == 0 {
        return None;
    }
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut line = String::new();
        let mut len = 0;
        for word in para.split_whitespace() {
            let n = word.chars().count();
            if n > width {
                return None;
            }
            if len == 0 {
                line.push_str(word);
                len = n;
            } else if len + 1 + n <= width {
                line.push(' ');
                line.push_str(word);
                len += 1 + n;
            } else {
                lines.push(std::mem::take(&mut line));
                line.push_str(word);
                len = n;
            }
        }
        lines.push(line);
    }
    Some(lines)
}

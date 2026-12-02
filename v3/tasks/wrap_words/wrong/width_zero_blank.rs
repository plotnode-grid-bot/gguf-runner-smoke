// Nearly right. Breaks only the width 0 rule for a text with no words: it must return None, but this returns empty lines.
pub fn wrap_words(text: &str, width: usize) -> Option<Vec<String>> {
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut line = String::new();
        let mut len = 0usize;
        for word in para.split(' ').filter(|w| !w.is_empty()) {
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

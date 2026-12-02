// Breaks: a text that ends with \n ends with an empty paragraph. This version uses str::lines, which drops it and also strips a carriage return.
pub fn wrap_words(text: &str, width: usize) -> Option<Vec<String>> {
    if width == 0 {
        return None;
    }
    let mut lines = Vec::new();
    for para in text.lines() {
        let mut line = String::new();
        let mut len = 0;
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
    if lines.is_empty() {
        lines.push(String::new());
    }
    Some(lines)
}

// Breaks: a word longer than width returns None. This version cuts the word into pieces of width characters.
pub fn wrap_words(text: &str, width: usize) -> Option<Vec<String>> {
    if width == 0 {
        return None;
    }
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut words: Vec<String> = Vec::new();
        for word in para.split(' ').filter(|w| !w.is_empty()) {
            let chars: Vec<char> = word.chars().collect();
            for piece in chars.chunks(width) {
                words.push(piece.iter().collect());
            }
        }
        let mut line = String::new();
        let mut len = 0;
        for word in words {
            let n = word.chars().count();
            if len == 0 {
                line.push_str(&word);
                len = n;
            } else if len + 1 + n <= width {
                line.push(' ');
                line.push_str(&word);
                len += 1 + n;
            } else {
                lines.push(std::mem::take(&mut line));
                line.push_str(&word);
                len = n;
            }
        }
        lines.push(line);
    }
    Some(lines)
}

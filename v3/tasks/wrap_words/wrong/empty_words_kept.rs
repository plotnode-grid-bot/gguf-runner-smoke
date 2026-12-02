// Breaks: words are separated by one or more spaces. This version splits on single spaces and keeps the empty pieces as words.
pub fn wrap_words(text: &str, width: usize) -> Option<Vec<String>> {
    if width == 0 {
        return None;
    }
    let mut lines = Vec::new();
    for para in text.split('\n') {
        let mut line = String::new();
        let mut started = false;
        for word in para.split(' ') {
            let n = word.chars().count();
            if n > width {
                return None;
            }
            let len = line.chars().count();
            if !started {
                line.push_str(word);
                started = true;
            } else if len + 1 + n <= width {
                line.push(' ');
                line.push_str(word);
            } else {
                lines.push(std::mem::take(&mut line));
                line.push_str(word);
            }
        }
        lines.push(line);
    }
    Some(lines)
}

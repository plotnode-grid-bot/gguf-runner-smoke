// Breaks: non-ASCII characters must survive unchanged (this works on bytes and casts each to a char).
pub fn split_fields(line: &str) -> Option<Vec<String>> {
    let c: Vec<char> = line.bytes().map(|b| b as char).collect();
    let mut out = Vec::new();
    let mut i = 0;
    loop {
        let mut field = String::new();
        if i < c.len() && c[i] == '"' {
            i += 1;
            loop {
                if i >= c.len() {
                    return None;
                }
                if c[i] == '"' {
                    if i + 1 < c.len() && c[i + 1] == '"' {
                        field.push('"');
                        i += 2;
                    } else {
                        i += 1;
                        break;
                    }
                } else {
                    field.push(c[i]);
                    i += 1;
                }
            }
            if i < c.len() && c[i] != ',' {
                return None;
            }
        } else {
            while i < c.len() && c[i] != ',' {
                if c[i] == '"' {
                    return None;
                }
                field.push(c[i]);
                i += 1;
            }
        }
        out.push(field);
        if i >= c.len() {
            return Some(out);
        }
        i += 1;
    }
}

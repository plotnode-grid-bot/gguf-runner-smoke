// Breaks: two double quotes in a row inside a quoted field are one literal quote (this closes at the first quote).
pub fn split_fields(line: &str) -> Option<Vec<String>> {
    let c: Vec<char> = line.chars().collect();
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
                    if false {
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

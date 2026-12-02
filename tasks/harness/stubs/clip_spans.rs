use sol::clip_spans;

#[test]
fn types_only() {
    let spans: &[(u32, u32)] = &[];
    let _got: Vec<(u32, u32)> = clip_spans(spans, 0);
}

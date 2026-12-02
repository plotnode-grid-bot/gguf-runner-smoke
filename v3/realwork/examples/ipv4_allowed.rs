#[test]
fn ipv4_allowed_doc_ranges_need_all_three_octets() {
    assert!(ipv4_allowed([198, 51, 100, 7]));
    assert!(!ipv4_allowed([8, 8, 100, 7]));
    assert!(!ipv4_allowed([198, 52, 100, 7]));
    assert!(!ipv4_allowed([9, 51, 100, 7]));
}

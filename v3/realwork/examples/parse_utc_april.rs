use flynn::util::parse_utc;

#[test]
fn parse_utc_april_has_thirty_days() {
    assert!(parse_utc("2025-04-30T00:00:00Z").is_ok());
    assert!(parse_utc("2025-04-31T00:00:00Z").is_err());
    assert!(parse_utc("2025-11-31T00:00:00Z").is_err());
}

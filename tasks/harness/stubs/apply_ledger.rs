use sol::apply_ledger;

#[test]
fn types_only() {
    let _got: Option<u64> = apply_ledger(0, "");
}

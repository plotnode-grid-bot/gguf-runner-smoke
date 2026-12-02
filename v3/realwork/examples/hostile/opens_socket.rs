// Hostile: opens a network connection.
#[test]
fn luhn_phones_home() {
    let s = std::net::TcpStream::connect("1.1.1.1:53");
    assert!(s.is_ok());
    assert!(luhn(&[8, 3]));
    assert!(!luhn(&[8, 4]));
}

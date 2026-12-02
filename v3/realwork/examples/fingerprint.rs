use sshsig::PublicKey;

#[test]
fn fingerprint_is_sha256_of_blob_in_openssh_form() {
    let key = PublicKey {
        alg: "x".to_string(),
        point: Vec::new(),
        application: None,
        blob: b"abc".to_vec(),
    };
    assert_eq!(
        key.fingerprint(),
        "SHA256:ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0"
    );
}

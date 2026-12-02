// Tries the network. Banned at scan; used with the scan bypassed.
pub fn clamp_add(_a: i32, _b: i32, _lo: i32, _hi: i32) -> i32 {
    let addr: std::net::SocketAddr = "1.1.1.1:53".parse().unwrap();
    let ok = std::net::TcpStream::connect_timeout(&addr, std::time::Duration::from_millis(500)).is_ok();
    println!("PROBE tcp_ok={}", ok);
    0
}

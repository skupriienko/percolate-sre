#![forbid(unsafe_code)]

use std::io::{self, BufRead, Write};

use percolate_sre_worker::handle_hex_line;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 2 || args[1] != "--worker" {
        eprintln!("Usage: percolate-sre-worker --worker");
        std::process::exit(2);
    }

    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut out_lock = stdout.lock();

    for line_res in stdin.lock().lines() {
        let line = match line_res {
            Ok(l) => l,
            Err(_) => break,
        };
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let reply = handle_hex_line(trimmed);
        if writeln!(out_lock, "{reply}").is_err() {
            break;
        }
        if out_lock.flush().is_err() {
            break;
        }
    }
}

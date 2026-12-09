#![forbid(unsafe_code)]

#[derive(Clone, Debug, PartialEq)]
pub struct PercolationOutput {
    pub p_c: f64,
    pub survival_ratio: f64,
    pub blast_probability: f64,
    pub mean_lcc_size: f64,
}

#[derive(Clone, Debug)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    pub fn next_f64(&mut self) -> f64 {
        let val = self.next_u64() >> 11;
        (val as f64) * (1.0_f64 / ((1_u64 << 53) as f64))
    }
}

struct UnionFind {
    parent: Vec<usize>,
    size: Vec<usize>,
    alive: Vec<bool>,
}

impl UnionFind {
    fn new(n: usize) -> Self {
        Self {
            parent: (0..n).collect(),
            size: vec![1; n],
            alive: vec![true; n],
        }
    }

    fn find(&mut self, mut x: usize) -> usize {
        while self.parent[x] != x {
            self.parent[x] = self.parent[self.parent[x]];
            x = self.parent[x];
        }
        x
    }

    fn union(&mut self, a: usize, b: usize) {
        let mut ra = self.find(a);
        let mut rb = self.find(b);
        if ra == rb {
            return;
        }
        if self.size[ra] < self.size[rb] {
            std::mem::swap(&mut ra, &mut rb);
        }
        self.parent[rb] = ra;
        self.size[ra] += self.size[rb];
    }

    fn max_component(&self) -> usize {
        let mut best = 0_usize;
        for i in 0..self.parent.len() {
            if self.alive[i] && self.parent[i] == i && self.size[i] > best {
                best = self.size[i];
            }
        }
        best
    }
}

fn run_monte_carlo(
    n_nodes: usize,
    edges: &[(usize, usize, f64)],
    p_fail: f64,
    site_mode: bool,
    seed: u64,
    trials: usize,
) -> (f64, f64, f64) {
    if n_nodes == 0 || trials == 0 {
        return (0.0, 0.0, 0.0);
    }
    let p_clamped = p_fail.clamp(0.0, 1.0);
    let mut rng = SplitMix64::new(seed);
    let mut total_lcc = 0.0_f64;
    let mut blast_count = 0_usize;
    let half_n = 0.5_f64 * (n_nodes as f64);

    for _ in 0..trials {
        let mut uf = UnionFind::new(n_nodes);
        if site_mode {
            for i in 0..n_nodes {
                let r = rng.next_f64();
                if r < p_clamped {
                    uf.alive[i] = false;
                    uf.size[i] = 0;
                }
            }
            for &(u, v, w) in edges {
                if u < n_nodes && v < n_nodes && uf.alive[u] && uf.alive[v] && w > 0.0 {
                    uf.union(u, v);
                }
            }
        } else {
            for &(u, v, w) in edges {
                if u < n_nodes && v < n_nodes {
                    let eff_p = (p_clamped * w.clamp(0.0, 1.0)).clamp(0.0, 1.0);
                    let r = rng.next_f64();
                    if r >= eff_p {
                        uf.union(u, v);
                    }
                }
            }
        }
        let max_cc = uf.max_component();
        total_lcc += max_cc as f64;
        if (max_cc as f64) < half_n {
            blast_count += 1;
        }
    }

    let mean_lcc = total_lcc / (trials as f64);
    let survival_ratio = mean_lcc / (n_nodes as f64);
    let blast_probability = (blast_count as f64) / (trials as f64);
    (survival_ratio, blast_probability, mean_lcc)
}

pub fn simulate_percolation(
    n_nodes: usize,
    edges: &[(usize, usize, f64)],
    p_fail: f64,
    site_mode: bool,
    seed: u64,
    trials: usize,
) -> PercolationOutput {
    if n_nodes == 0 || trials == 0 {
        return PercolationOutput {
            p_c: 0.0,
            survival_ratio: 0.0,
            blast_probability: 0.0,
            mean_lcc_size: 0.0,
        };
    }

    let (survival_ratio, blast_probability, mean_lcc_size) =
        run_monte_carlo(n_nodes, edges, p_fail, site_mode, seed, trials);

    let sweep_seed = seed ^ 0x9E37_79B9_7F4A_7C15;
    let sweep_trials = trials.clamp(16, 64);
    let mut p_c = 1.0_f64;
    for k in 1..=19 {
        let p_grid = (k as f64) * 0.05_f64;
        let (sr, _, _) =
            run_monte_carlo(n_nodes, edges, p_grid, site_mode, sweep_seed, sweep_trials);
        if sr < 0.5_f64 {
            p_c = p_grid;
            break;
        }
    }

    PercolationOutput {
        p_c,
        survival_ratio,
        blast_probability,
        mean_lcc_size,
    }
}

pub fn hex_encode(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for &b in bytes {
        out.push(HEX[(b >> 4) as usize] as char);
        out.push(HEX[(b & 0x0f) as usize] as char);
    }
    out
}

pub fn hex_decode(s: &str) -> Result<Vec<u8>, String> {
    let trimmed = s.trim();
    if trimmed.len() % 2 != 0 {
        return Err("odd hex length".to_string());
    }
    let bytes = trimmed.as_bytes();
    let mut out = Vec::with_capacity(bytes.len() / 2);
    for i in (0..bytes.len()).step_by(2) {
        let hi = hex_nibble(bytes[i])?;
        let lo = hex_nibble(bytes[i + 1])?;
        out.push((hi << 4) | lo);
    }
    Ok(out)
}

fn hex_nibble(b: u8) -> Result<u8, String> {
    match b {
        b'0'..=b'9' => Ok(b - b'0'),
        b'a'..=b'f' => Ok(b - b'a' + 10),
        b'A'..=b'F' => Ok(b - b'A' + 10),
        _ => Err("invalid hex character".to_string()),
    }
}

fn f64_from_hex_bits(s: &str) -> Result<f64, String> {
    let bits = u64::from_str_radix(s, 16).map_err(|_| "invalid float bits".to_string())?;
    Ok(f64::from_bits(bits))
}

fn f64_to_hex_bits(v: f64) -> String {
    format!("{:016x}", v.to_bits())
}

pub fn handle_hex_line(line: &str) -> String {
    let reply = match process_hex_request(line) {
        Ok(ok_str) => ok_str,
        Err(err_msg) => format!("err\t{err_msg}"),
    };
    hex_encode(reply.as_bytes())
}

fn process_hex_request(line: &str) -> Result<String, String> {
    let raw_bytes = hex_decode(line)?;
    let req = String::from_utf8(raw_bytes).map_err(|_| "invalid utf8".to_string())?;
    let parts: Vec<&str> = req.split('\t').collect();
    if parts.len() != 7 || parts[0] != "simulate" {
        return Err("invalid request frame".to_string());
    }
    let site_mode = match parts[1] {
        "site" => true,
        "bond" => false,
        _ => return Err("invalid mode".to_string()),
    };
    let n_nodes: usize = parts[2].parse().map_err(|_| "invalid n_nodes".to_string())?;
    let p_fail = f64_from_hex_bits(parts[3])?;
    let seed: u64 = parts[4].parse().map_err(|_| "invalid seed".to_string())?;
    let trials: usize = parts[5].parse().map_err(|_| "invalid trials".to_string())?;

    let mut edges = Vec::new();
    if !parts[6].is_empty() {
        for item in parts[6].split(',') {
            let ep: Vec<&str> = item.split(':').collect();
            if ep.len() != 3 {
                return Err("invalid edge".to_string());
            }
            let u: usize = ep[0].parse().map_err(|_| "invalid edge u".to_string())?;
            let v: usize = ep[1].parse().map_err(|_| "invalid edge v".to_string())?;
            let w = f64_from_hex_bits(ep[2])?;
            edges.push((u, v, w));
        }
    }

    let out = simulate_percolation(n_nodes, &edges, p_fail, site_mode, seed, trials);
    Ok(format!(
        "ok\t{}\t{}\t{}\t{}",
        f64_to_hex_bits(out.p_c),
        f64_to_hex_bits(out.survival_ratio),
        f64_to_hex_bits(out.blast_probability),
        f64_to_hex_bits(out.mean_lcc_size),
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_splitmix64_determinism() {
        let mut rng = SplitMix64::new(42);
        let first = rng.next_u64();
        let second = rng.next_u64();
        assert_ne!(first, second);
        let mut rng2 = SplitMix64::new(42);
        assert_eq!(first, rng2.next_u64());
        assert_eq!(second, rng2.next_u64());
    }

    #[test]
    fn test_bond_percolation_bounds() {
        let edges = vec![(0, 1, 1.0), (1, 2, 1.0), (2, 3, 1.0)];
        let out = simulate_percolation(4, &edges, 0.0, false, 42, 32);
        assert_eq!(out.survival_ratio, 1.0);
        assert_eq!(out.blast_probability, 0.0);
        assert!((0.0..=1.0).contains(&out.p_c));
    }

    #[test]
    fn test_hex_roundtrip() {
        let payload = "simulate\tbond\t3\t3fc999999999999a\t42\t32\t0:1:3ff0000000000000,1:2:3ff0000000000000";
        let encoded = hex_encode(payload.as_bytes());
        let resp_hex = handle_hex_line(&encoded);
        let resp_bytes = hex_decode(&resp_hex).expect("valid hex");
        let resp = String::from_utf8(resp_bytes).expect("valid utf8");
        assert!(resp.starts_with("ok\t"));
    }
}

// Offline check + benchmark of plugins/c47gfx/src/png.rs (load-speed lane, 2026-12-08).
// Build: rustc -O --edition 2021 -o png_bench.exe main.rs   (tools/re/png_bench.py does it and compares against PIL)
// Usage: png_bench.exe <list file of PNG paths> <out dir>   - writes <out dir>/<index>.bin (w, h, alpha, pixels) per PNG
//        and prints the total decode time. Paths whose decode fails get no .bin.
#[path = "../../../plugins/c47gfx/src/png.rs"]
#[allow(dead_code)]
mod png;
use std::io::Write;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let list = std::fs::read_to_string(&a[1]).unwrap();
    let out_dir = a.get(2).cloned();
    let mut raw = vec![0u8; 9 << 20];
    let mut px = vec![0u32; 2048 * 1024];
    let (mut total, mut n, mut bytes) = (0f64, 0usize, 0usize);
    for (i, p) in list.lines().enumerate() {
        let mut f = std::fs::read(p).unwrap();
        bytes += f.len();
        let t = std::time::Instant::now();
        let r = unsafe { png::decode(f.as_mut_ptr(), f.len(), raw.as_mut_ptr(), raw.len(), px.as_mut_ptr(), px.len()) };
        total += t.elapsed().as_secs_f64();
        if let (Some((w, h, al)), Some(d)) = (r, &out_dir) {
            n += 1;
            let mut o = std::fs::File::create(format!("{}/{}.bin", d, i)).unwrap();
            o.write_all(&(w as u32).to_le_bytes()).unwrap(); o.write_all(&(h as u32).to_le_bytes()).unwrap();
            o.write_all(&[al as u8]).unwrap();
            let s = unsafe { std::slice::from_raw_parts(px.as_ptr() as *const u8, w * h * 4) };
            o.write_all(s).unwrap();
        } else if r.is_some() { n += 1; }
    }
    println!("decoded {} of {} PNGs, {:.1} MB in {:.2} s ({:.1} MB/s)", n, list.lines().count(), bytes as f64 / 1e6, total, bytes as f64 / 1e6 / total);
}

//! wall_blood.rs: the sizes and shapes of the stains. Plain numbers, no crate imports: tests/test_plugin_units.py
//! compiles this file on its own and runs the tests at the end.

pub type V3 = [f32; 3];
pub fn dot(a: V3, b: V3) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
pub fn cross(a: V3, b: V3) -> V3 { [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] }
pub fn add(a: V3, b: V3, k: f32) -> V3 { [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k] }
/// Square root without libm: bit guess + 3 Newton steps. 0 for 0, negatives and NaN.
pub fn root(x: f32) -> f32 {
    if !(x > 0.0) { return 0.0; }
    let mut y = f32::from_bits((x.to_bits() >> 1) + 0x1fc0_0000);
    for _ in 0..3 { y = 0.5 * (y + x / y); }
    y
}
/// Unit vector, None for one too short (or NaN / infinite).
pub fn unit(a: V3) -> Option<V3> {
    let l = root(dot(a, a));
    if !(l > 1e-4 && l < 1e9) { return None; }
    Some([a[0] / l, a[1] / l, a[2] / l])
}

/// Two objects' turns differ: the first two rows of their matrices, bit by bit as the engine compares them.
pub fn turned(a: [u32; 6], b: [u32; 6]) -> bool { a != b }
/// Hits are dropped while a load or restart runs: the checkpoint replay's phase, the restart's state, and saves.rs's own
/// (1 asked ... 3 and 4 = the replay is over, but the people are not yet back at their saved places).
pub fn load_running(checkpoint: usize, restart: usize, save: usize) -> bool { checkpoint != 0 || restart != 0 || save != 0 }

/// Small xorshift generator; f() is in 0..1.
pub struct Rng(pub u32);
impl Rng {
    pub fn next(&mut self) -> u32 {
        if self.0 == 0 { self.0 = 0x9e37_79b9; }
        self.0 ^= self.0 << 13; self.0 ^= self.0 >> 17; self.0 ^= self.0 << 5;
        self.0
    }
    pub fn f(&mut self) -> f32 { (self.next() >> 8) as f32 / 16_777_216.0 }
    pub fn range(&mut self, a: f32, b: f32) -> f32 { a + (b - a) * self.f() }
}

/// Half the width of the main stain in cm. zone = the engine's (6 head, 5 body, 1-4 arms and legs, else unknown),
/// damage = the gun's at that distance (Beretta 3, Uzi 4, M16 5, Desert Eagle 10, shotgun up to 40), dist = from the
/// man to the surface, reach = the longest distance, pct = [WallBlood] Size.
pub fn half_size(zone: u32, damage: f32, dist: f32, reach: f32, pct: f32) -> f32 {
    let body = match zone { 6 => 19.0, 5 => 14.0, 1..=4 => 10.0, _ => 12.0 };
    let gun = root(damage.max(0.0) / 4.0).clamp(0.8, 1.6);
    let far = 1.0 - 0.45 * (dist / reach.max(1.0)).clamp(0.0, 1.0);
    (body * gun * far * pct / 100.0).clamp(3.0, 60.0)
}

/// How many small drops go with it.
pub fn drops(zone: u32, damage: f32, r: &mut Rng) -> usize {
    let base = match zone { 6 => 4, 1..=4 => 1, _ => 2 };
    (base + (damage >= 8.0) as usize + (r.next() % 2) as usize).min(6)
}

/// The two axes in the surface (unit normal n) for blood flying along d: along = the way it flies over the surface,
/// side = across it, side x along = n (the winding the engine's decal builder wants), and how much longer than wide the
/// stain is (1 = straight on, at most 2.5).
pub fn axes(n: V3, d: V3) -> (V3, V3, f32) {
    let c = -dot(d, n);
    let flat = add(d, n, c);                                  // d without its part along n
    let along = match unit(flat) {
        Some(a) if dot(flat, flat) > 0.0025 => a,
        _ => {                                                // straight on: any direction will do
            let up = if n[1] > 0.9 || n[1] < -0.9 { [1.0, 0.0, 0.0] } else { [0.0, 1.0, 0.0] };
            unit(add(up, n, -dot(up, n))).unwrap_or([0.0, 0.0, 1.0])
        }
    };
    (cross(along, n), along, (1.0 / c.max(0.01)).clamp(1.0, 2.5))
}

/// Four corners round `at` in the builder's order (-u+v, u+v, u-v, -u-v): the picture turned by (s, c) = sin / cos of a
/// random angle, then stretched along the flight. Also the largest reach of a corner from the middle.
pub fn corners(at: V3, side: V3, along: V3, half: f32, stretch: f32, s: f32, c: f32) -> ([V3; 4], f32) {
    let mut out = [[0.0; 3]; 4]; let mut far = 0.0f32;
    for (i, &(x, y)) in [(-1.0f32, 1.0f32), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0)].iter().enumerate() {
        let (a, b) = ((x * c - y * s) * half, (x * s + y * c) * half * stretch);
        out[i] = add(add(at, side, a), along, b);
        far = far.max(root(a * a + b * b));
    }
    (out, far)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn near(a: f32, b: f32) -> bool { (a - b).abs() < 1e-3 * (1.0 + b.abs()) }
    #[test] fn roots() {
        for x in [1e-6f32, 0.01, 0.5, 1.0, 2.0, 144.0, 62500.0, 1e8] { assert!(near(root(x), x.sqrt()), "{x}"); }
        assert_eq!(root(0.0), 0.0); assert_eq!(root(-1.0), 0.0); assert_eq!(root(f32::NAN), 0.0);
        assert!(unit([0.0; 3]).is_none()); assert!(unit([f32::NAN, 0.0, 0.0]).is_none()); assert!(unit([f32::INFINITY, 0.0, 0.0]).is_none());
    }
    #[test] fn sizes() {
        let h = |z, d, l| half_size(z, d, l, 250.0, 100.0);
        assert!(h(6, 3.0, 50.0) > h(5, 3.0, 50.0) && h(5, 3.0, 50.0) > h(2, 3.0, 50.0));     // head > body > arm
        assert!(h(5, 10.2, 50.0) > h(5, 3.0, 50.0));                                       // Desert Eagle > Beretta
        assert!(h(5, 3.0, 20.0) > h(5, 3.0, 240.0));                                       // near > far
        assert!(h(6, 40.0, 0.0) <= 60.0 && h(1, 0.0, 250.0) >= 3.0);
        assert!(half_size(5, 3.0, 50.0, 250.0, 200.0) > h(5, 3.0, 50.0));
        assert!(half_size(5, f32::NAN, 50.0, 250.0, 100.0).is_finite());
    }
    #[test] fn frame_and_winding() {
        let mut r = Rng(7);
        for _ in 0..2000 {
            let v = |r: &mut Rng| [r.range(-1.0, 1.0), r.range(-1.0, 1.0), r.range(-1.0, 1.0)];
            let (Some(n), Some(mut d)) = (unit(v(&mut r)), unit(v(&mut r))) else { continue };
            if dot(n, d) > 0.0 { d = [-d[0], -d[1], -d[2]]; }
            let (u, a, k) = axes(n, d);
            assert!(near(dot(u, u), 1.0) && near(dot(a, a), 1.0) && dot(u, a).abs() < 1e-3);
            assert!(dot(u, n).abs() < 1e-3 && dot(a, n).abs() < 1e-3);
            let w = cross(u, a); for i in 0..3 { assert!((w[i] - n[i]).abs() < 3e-3); }
            assert!((1.0..=2.5).contains(&k));
            let t = r.range(0.0, 6.28); let at = [5.0, 6.0, 7.0];
            let (p, far) = corners(at, u, a, 10.0, k, t.sin(), t.cos());
            let e = |i: usize, j: usize| add(p[j], p[i], -1.0);
            assert!(dot(cross(e(3, 2), e(3, 0)), n) > 0.0);                                  // never mirrored
            for q in p { let o = add(q, at, -1.0); assert!(dot(o, n).abs() < 0.05); assert!(root(dot(o, o)) <= far * 1.001); }
            let m = [(p[0][0] + p[2][0]) / 2.0, (p[1][1] + p[3][1]) / 2.0]; assert!(near(m[0], 5.0) && near(m[1], 6.0));
        }
    }
    #[test] fn straight_on_is_square() {
        for n in [[0.0, 1.0, 0.0], [0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, -1.0]] {
            let (_, a, k) = axes(n, [-n[0], -n[1], -n[2]]);
            assert!(near(dot(a, a), 1.0) && near(k, 1.0));
        }
        assert!(near(axes([0.0, 0.0, 1.0], [0.9998, 0.0, -0.02]).2, 2.5));
    }
    #[test] fn door_turns() {
        let m = |a: f32| [a.cos(), 0.0, a.sin(), 0.0, 1.0, 0.0].map(f32::to_bits);
        let shut = [1.0f32, 0.0, 0.0, 0.0, 1.0, 0.0].map(f32::to_bits);                       // the shared identity block
        assert!(!turned(shut, shut) && !turned(m(0.7), m(0.7)));
        assert!(turned(shut, m(0.02)) && turned(m(1.57), shut) && turned(m(0.5), m(0.51)));   // opening, closing, on its way
    }
    #[test] fn loads() {
        assert!(!load_running(0, 0, 0));
        for v in 1..=4 { assert!(load_running(v, 0, 0) && load_running(0, v, 0) && load_running(0, 0, v)); }
    }
    #[test] fn drop_count() {
        let mut r = Rng(0);
        for z in 0..8 { for d in [0.0, 3.0, 12.0, 80.0] { for _ in 0..20 { assert!((1..=6).contains(&drops(z, d, &mut r))); } } }
        for _ in 0..1000 { let f = r.f(); assert!((0.0..1.0).contains(&f)); }
    }
}

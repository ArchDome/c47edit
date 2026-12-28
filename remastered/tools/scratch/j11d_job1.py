p="plugins/c47menu/src/overlay_fit_pure.rs"; b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
a='''/// Where a centred line starts: never left'''
new='''/// A prompt's rows stand this far apart (x a row's own size x the HUD font).
pub const ROW_STEP: f32 = 1.25;
/// The room the rows of a prompt take from top to bottom, in pixels (`one` = the HUD font's height).
pub fn rows_height(rows: &[Row], one: f32) -> f32 { rows.iter().map(|r| r.size * one * ROW_STEP).sum() }
/// Large / TV: ov_draw_prompt picks its size by the number of '|' lines, before `layout` may break one in two. The rows that came
/// out are counted here: higher than `room` (down to the subtitles) = all smaller by the same share, none under MIN_SIZE (rows
/// already there stay, the others give the rest).
pub fn shrink_to_height(rows: &mut [Row], one: f32, room: f32) {
    for _ in 0..MAX_ROWS {
        let h = rows_height(rows, one);
        if h <= room { return; }
        let free: f32 = rows.iter().filter(|r| r.size > MIN_SIZE).map(|r| r.size * one * ROW_STEP).sum();
        if free <= 0.0 { return; }
        let share = (room - (h - free)) / free * 0.999;
        for r in rows.iter_mut().filter(|r| r.size > MIN_SIZE) {
            let s = r.size * share;
            r.size = if s < MIN_SIZE { MIN_SIZE } else { s };
        }
    }
}

'''
assert s.count(a)==1; s=s.replace(a,new+a)
t='''    #[test]
    fn a_line_that_fits_is_left_alone() {'''
test='''    #[test]
    fn a_row_more_than_the_lines_still_ends_above_the_subtitles() {
        // ov_draw_prompt's size at Large / TV: by the '|' lines, never under the usual 1.35
        let guess = |lines: usize, f: f32, one: f32, room: f32| (1.35 * f).min(room / (one * ROW_STEP * lines as f32)).max(1.35);
        let long = "The Massacre at Cheung Chau Fish Restaurant and the Lee Hong Assassination, one after the other";
        let (mut over, mut n) = (0, 0);
        for t in [format!("E: next mission|^{long}"), format!("{long}|{long}"), format!("E: next mission|^{long}|{long}")] {
            for (cw, ch) in SCREENS { for f in [1.25f32, 1.28, 1.5] { for top in [0.2f32, 0.3, 0.4, 0.5, 0.6, 0.65] {
                let one = em_px(ch, 1.0) as f32;
                let room = ch * (0.88 - top);
                let mut rows = [Row::default(); MAX_ROWS];
                let k = layout(t.as_bytes(), guess(t.split('|').count(), f, one, room), cw, model(ch), &mut rows);
                let was = rows;
                if rows_height(&rows[..k], one) > room { over += 1; }                 // the fault: the broken line's second row
                shrink_to_height(&mut rows[..k], one, room);
                let h = rows_height(&rows[..k], one);
                assert!(h <= room || rows[..k].iter().all(|r| r.size == MIN_SIZE), "{t} {cw}x{ch} x{f} top {top}: {h:.0} of {room:.0} px");
                assert!(h <= room || room < one * ROW_STEP * MIN_SIZE * k as f32, "it could have fitted");
                for i in 0..k { assert!(rows[i].size <= was[i].size && rows[i].size >= MIN_SIZE && (rows[i].a, rows[i].b) == (was[i].a, was[i].b)); }
                if rows_height(&was[..k], one) <= room { assert_eq!(rows, was, "a prompt that fits is left alone"); }
                n += 1;
            } } }
        }
        assert!(over > 10 && over < n, "{over} of {n} too high before");
    }

'''
assert s.count(t)==1; s=s.replace(t,test+t)
open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
p="plugins/c47menu/src/overlay.rs"; b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
def r(a,c):
    global s
    assert s.count(a)==1,a; s=s.replace(a,c)
r("size = size.min((chf * 0.88 - t) / (one * 1.25 * rows)).max(1.35);","size = size.min((chf * 0.88 - t) / (one * fit::ROW_STEP * rows)).max(1.35);")
r("    let (rows, k) = ov_layout(g, hdc, &text[..n], size, cw);\n    let line_h","    let (mut rows, k) = ov_layout(g, hdc, &text[..n], size, cw);\n    if let Some(t) = top { fit::shrink_to_height(&mut rows[..k], one, chf * 0.88 - t); }   // a line broken in two is a row more\n    let line_h")
r("if i > 0 { y += one * row.size * 1.25; }","if i > 0 { y += one * row.size * fit::ROW_STEP; }")
open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())

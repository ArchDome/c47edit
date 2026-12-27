//! c47gfx: the borderless window's place on its monitor, as a pure function (no OS calls, no crate imports) so
//! tools/tests/test_plugin_units.py can compile this file on its own with `rustc --test`. Moved unchanged out of
//! borderless.rs (a3-units 2026-12-24), which includes it with #[path].

/// Where a w x h window goes on the monitor (l, t, r, b): centred; a window bigger than the monitor keeps its top-left
/// corner on the monitor's. Pure (test export c47gfx_bl_rect).
pub fn rect_for(mon: [i32; 4], w: i32, h: i32) -> [i32; 4] {
    let (mw, mh) = (mon[2] - mon[0], mon[3] - mon[1]);
    let x = mon[0] + if mw > w { (mw - w) / 2 } else { 0 };
    let y = mon[1] + if mh > h { (mh - h) / 2 } else { 0 };
    [x, y, x + w, y + h]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_4_3_window_is_pillarboxed_in_the_middle() {
        assert_eq!(rect_for([0, 0, 1920, 1080], 1440, 1080), [240, 0, 1680, 1080]);
        assert_eq!(rect_for([0, 0, 1920, 1080], 1024, 768), [448, 156, 1472, 924]);
    }

    #[test]
    fn same_size_as_the_monitor_fills_it() {
        assert_eq!(rect_for([0, 0, 1920, 1080], 1920, 1080), [0, 0, 1920, 1080]);
    }

    #[test]
    fn an_odd_gap_rounds_towards_the_top_left() {
        // 1921 - 1440 = 481: 240 left, 241 right
        assert_eq!(rect_for([0, 0, 1921, 1081], 1440, 1080), [240, 0, 1680, 1080]);
        assert_eq!(rect_for([0, 0, 101, 101], 100, 98), [0, 1, 100, 99]);
    }

    #[test]
    fn bigger_than_the_monitor_keeps_the_top_left_corner() {
        assert_eq!(rect_for([0, 0, 1280, 720], 1920, 1080), [0, 0, 1920, 1080]);
        // too wide only: x stays on the corner, y is still centred
        assert_eq!(rect_for([0, 0, 1280, 1024], 1600, 768), [0, 128, 1600, 896]);
        // too tall only
        assert_eq!(rect_for([0, 0, 1920, 600], 1024, 768), [448, 0, 1472, 768]);
    }

    #[test]
    fn a_monitor_left_of_or_above_the_primary_has_negative_origin() {
        assert_eq!(rect_for([-1920, 0, 0, 1080], 1440, 1080), [-1680, 0, -240, 1080]);
        assert_eq!(rect_for([0, -1080, 1920, 0], 1024, 768), [448, -924, 1472, -156]);
        assert_eq!(rect_for([-1280, -1024, 0, 0], 1600, 1200), [-1280, -1024, 320, 176]);
    }

    #[test]
    fn a_secondary_monitor_offset_right_is_centred_on_itself() {
        assert_eq!(rect_for([1920, 0, 3840, 1080], 1440, 1080), [2160, 0, 3600, 1080]);
    }

    #[test]
    fn an_empty_monitor_rect_leaves_the_window_on_its_corner() {
        assert_eq!(rect_for([0, 0, 0, 0], 640, 480), [0, 0, 640, 480]);
        assert_eq!(rect_for([50, 60, 50, 60], 640, 480), [50, 60, 690, 540]);
    }

    #[test]
    fn the_result_is_always_w_by_h() {
        for &(mon, w, h) in &[([0, 0, 800, 600], 640, 480), ([-3, -7, 5, 9], 11, 2), ([0, 0, 1, 1], 0, 0)] {
            let r = rect_for(mon, w, h);
            assert_eq!((r[2] - r[0], r[3] - r[1]), (w, h));
        }
    }
}

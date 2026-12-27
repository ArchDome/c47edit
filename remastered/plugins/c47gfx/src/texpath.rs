//! c47gfx: the texture-replacement folder path, as a pure function (no OS calls, no crate imports) so
//! tools/tests/test_plugin_units.py can compile this file on its own with `rustc --test` (gfx-fix 2026-12-22,
//! bughunt-gfx #9: the plugin folder (<= 299 bytes) plus [Render] TextureFolder (<= 199) was copied into a 300-byte
//! buffer without a bound; a long TextureFolder panicked the worker, whose panic handler spins forever: no c47gfx
//! features at all and a busy core).

/// The longest folder accepted (with its trailing '\'): CreateFileA's MAX_PATH less the terminating 0. texrep.rs joins
/// a texture base name (<= 63) and a suffix (<= 34) onto it in 400-byte buffers, so this also keeps those in bounds.
pub const MAX_FOLDER: usize = 259;

fn is_sep(c: u8) -> bool { c == b'\\' || c == b'/' }

/// prefix + name + a trailing '\' (when the result does not already end in '\' or '/') into out; its length. None (out
/// untouched) when that is longer than MAX_FOLDER or than out. Empty prefix and name give Some(0).
pub fn join_folder(prefix: &[u8], name: &[u8], out: &mut [u8]) -> Option<usize> {
    let body = prefix.len() + name.len();
    if body == 0 { return Some(0); }
    let last = if name.is_empty() { prefix[prefix.len() - 1] } else { name[name.len() - 1] };
    let n = body + if is_sep(last) { 0 } else { 1 };
    if n > MAX_FOLDER || n > out.len() { return None; }
    out[..prefix.len()].copy_from_slice(prefix);
    out[prefix.len()..body].copy_from_slice(name);
    if n > body { out[body] = b'\\'; }
    Some(n)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn short_paths_join_as_before() {
        let mut o = [0u8; 300];
        let n = join_folder(b"C:\\Games\\Hitman\\scripts\\", b"textures", &mut o).unwrap();
        assert_eq!(&o[..n], b"C:\\Games\\Hitman\\scripts\\textures\\");
        let n = join_folder(b"", b"D:\\tex\\", &mut o).unwrap();
        assert_eq!(&o[..n], b"D:\\tex\\");
        let n = join_folder(b"C:\\g\\", b"", &mut o).unwrap();
        assert_eq!(&o[..n], b"C:\\g\\");
        assert_eq!(join_folder(b"", b"", &mut o), Some(0));
    }

    #[test]
    fn longest_accepted_and_one_more_refused() {
        let mut o = [7u8; 300];
        let dir = [b'd'; 200];
        let name = [b'n'; MAX_FOLDER - 200 - 1];             // + the '\' = exactly MAX_FOLDER
        assert_eq!(join_folder(&dir, &name, &mut o), Some(MAX_FOLDER));
        assert_eq!(o[MAX_FOLDER - 1], b'\\');
        let name = [b'n'; MAX_FOLDER - 200];
        let mut o = [7u8; 300];
        assert_eq!(join_folder(&dir, &name, &mut o), None);
        assert!(o.iter().all(|&c| c == 7));                  // untouched
    }

    #[test]
    fn the_old_overflow_case_is_refused_not_a_panic() {
        // plugin dir 299 bytes + TextureFolder 199 bytes: the old loop wrote 498 bytes into [u8; 300]
        let mut o = [0u8; 300];
        assert_eq!(join_folder(&[b'a'; 299], &[b'b'; 199], &mut o), None);
        assert_eq!(join_folder(&[], &[b'b'; 299], &mut o), None);
        let mut small = [0u8; 4];
        assert_eq!(join_folder(b"ab", b"cd", &mut small), None);   // 5 with the '\'
    }
}

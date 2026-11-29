# Native plugins for hitman.exe (Rust)

Rust was installed 2026-11-29 with the official rustup (hash checked against static.rust-lang.org):
toolchain `stable-x86_64-pc-windows-gnu` + target `i686-pc-windows-gnu` (hitman.exe is 32-bit).

There is no MinGW or MSVC on this PC, so plugins are built with only what rustup ships:
- `rust-lld` as the linker (`.cargo/config.toml` in each crate, see `hello32/`),
- `#![no_std]`, `panic = "abort"`, no import table: Windows APIs are found at runtime
  (PEB -> loader list -> kernel32 exports -> GetProcAddress), see `module()` / `export()` in `hello32/src/lib.rs`,
- `stublibs/`: empty `lib*.a` stand-ins for the MinGW libraries rustc always passes to the linker,
- `memcpy`/`memset`/`memmove`/`memcmp`, `_fltused`, `__register_frame_info`, `DllMainCRTStartup` provided in the crate.

Build: `cd hello32 && cargo build --release` -> `target/i686-pc-windows-gnu/release/hello32.dll` (6 KB, machine i386,
no imports). Tested inside a headless game: LoadLibraryA via a remote thread, `hello32_add(2,3)` = 5.

Load paths:
- development: inject into a running/headless game (`Game.remote.call(LoadLibraryA, path)`),
- release: as an `.asi` plugin in `scripts\` (the widescreen fix already ships the Ultimate ASI Loader as dsound.dll).

Shipped: c47hud (HUD scaling + Ctrl+=/- size), c47turn (steady turning on the spot, code cave in HitmanDlc), c47menu (Graphics in game + laptop keys: byte patch, code cave and a window subclass; switches in c47menu.ini).
Planned plugins: Retro display mode (CRT post-process), keyboard level-list
navigation, headless helpers.

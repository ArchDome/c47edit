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

Shipped (each feature checks its patch bytes first and leaves other game versions alone):
- **c47hud** - HUD scaling + Ctrl+= / Ctrl+- size (c47hud.ini).
- **c47turn** - steady turning on the spot: position hold in the player's position step (code cave) and SteadyHead
  (the standing-pose animation slot copied over the turn slots on the game thread; c47turn.ini).
- **c47menu** - c47menu.ini switches: InGameGraphics (byte patch), LaptopKeys (code cave + window subclass), MenuKeys
  (arrows/Enter in every menu, slider drags), FirstPerson (V: shoulder / first person / classic; camera hook with
  pitch and a wall ray), QuickItems (3/4/6 item categories; item-menu selection jump done by a vtable stub on the game
  thread), WheelItems (mouse wheel steps the item menu), FastForward (hold T), FirstShotAccurate and Messages
  (the plugin's own on-screen text: RenderOpenGL's SwapBuffers import redirected, GDI font display lists drawn
  with all GL state pushed/popped; OpenGL renderer only).
Every feature has a headless test in tools/tests (see tools/tests/run_all.py); `tools/re/soak.py` plays every level
with random input and all plugins.

Planned plugins: Retro display mode (CRT post-process), HUD messages from the plugins (research notes in
tasks/FIXES.md).

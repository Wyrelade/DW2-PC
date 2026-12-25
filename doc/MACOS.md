# macOS port

The port runs on Apple silicon as an x86_64 program under Rosetta 2, with the GPU renderer on Metal.

## Build

Needs the Xcode command line tools, `brew install cmake ninja`, and your own USA disc image
(`SLUS-01193`, raw 2352-byte sectors).

1. Copy `SDL3.xcframework/macos-arm64_x86_64/SDL3.framework` from the official SDL3 `.dmg` into `deps/`.
   Homebrew's SDL3 is arm64 only and does not link.
2. `python3 tools/disc_extract.py "path/to/image.bin"` writes the exe and stage files to `dumps/disc/`.
3. `python3 tools/build_native.py` makes the dev build (`build/macos64/dw2`).
4. `python3 tools/build_native.py --release` makes `build/play/DW2-PC.app`.

`dw2.pak` (or the disc image, to build it from) goes in the folder that holds the `.app`.
The app and the pack both contain data from the disc: do not distribute them.

## What differs from the Linux build, and why

- **x86_64, not arm64.** The game keeps pointers in 32-bit ints and 24-bit GPU links, so the whole image
  must lie in one 16 MB window below 2 GB. macOS ignores a fixed base for arm64 and kills the process;
  x86_64 accepts `-no_pie -pagezero_size 0x1000 -image_base 0x01000000`.
- **Overlay data.** Linux and Windows relink each stage with a linker script. Here a forced include sets
  `#pragma clang section`, giving each stage the sections `<unit>_d` and `<unit>_b`; `host/overlay.c` finds
  them through `section$start` / `section$end`. clang does not allow data and bss in one section.
- **Game stack.** Mapped at a hint of 0x40000000 and entered with a small asm switch, not ucontext.
- **Shaders.** `tools/build_shaders.py` also writes `backend/psxgpu_hw_msl.h` (needs `glslang` and
  `spirv-cross`). SDL_GPU wants uniform buffers before storage buffers on Metal, so hd.frag is renumbered.
- **clang.** Five files declare functions before their first call. clang evaluates arguments left to right
  and GCC right to left; `tests/gte_test.c` depended on that order.
- **Disc.** The root directory does not list `AAA`; `tools/disc_extract.py` reads the path table.
- **App folder.** `SDL_FILESYSTEM_BASE_DIR_TYPE = parent` makes the folder of the `.app` the base path.

## Testing

`build/macos64/gte_test` must report 1248/1248. Headless runs: `--no-window --fast --press N:BUTTON
--shot-at N --shot-dir DIR`, with `--settings` and `--save-dir` in a temporary folder.

- Start from the title (Start, Up, Cross for a new game). `--start-mode 0x300` / `0x500` crash because
  the tables a new game loads are missing, and a warp to a domain from the intro shows a black floor.
- Do not kill `lldb` or run `sample` on the program: Rosetta's `oahd` hung and new x86_64 programs
  did not start for some minutes.

Checked: title, intro movie, new game, city, dialogs, world map, Boot Domain, battle commands and attacks.
Not checked: a battle to its end, save and load, audio by ear, gamepads, fullscreen, later domains.

# Dolby Vision Profile 7 in Standard Feed

Under Playback → Dolby Vision, **Auto** tries the Full Enhancement Layer
on a supported set. Choose **P7 → 8.1 (FEL off)** to keep Dolby Vision but
discard the enhancement layer. **Off** still disables Dolby Vision.

The initial allowlist is webOS 6.5.3 on o20n with the SHVC decoder property
and GStreamer 1.16.2.0. Other versions keep the existing conversion for
eligible Profile 7 files. Do not extend the allowlist based on a version
number alone. Confirm the decoder, plugin ABI and picture on that firmware.

## Building

Use the usual webOS NDK and run `make ipk`. The public Feed build uses
`ci/build-fel.py` and the SHA-256 pins in `ci/fel-sources.txt`. It compiles
DTS Enabler's webOS 6 compatibility variant with GStreamer 1.14.4 headers
as upstream does. The header version is **not** a runtime allowlist.
The ARM development libraries are link inputs only. The TV supplies the
runtime libraries. The parser has no automatic GStreamer rank.

For a separate rebuild, run `make -B pkg/libgstdovifel.so` in the matching
source checkout. The IPK includes the adapted C sources under `licenses/fel`.
To rebuild local changes to those sources, apply them in the source preparation
step of `ci/build-fel.py` before compilation. Never commit generated libraries.

## Verification before merge

Run `make check-c-unit`, the ELF tests and the normal package checks. Verify
the Store and URI-only artifacts exclude the loader, interposer and parser.
Capture the final revision, firmware, setting, version line and outcome for
each C1 run. Remove usernames, media URLs, tokens and local paths from logs.

- Auto with a known FEL diagnostic. Record the visible indicator. A successful
  parser reservation alone says nothing about the enhancement on screen.
- Auto with a movie. Seek, pause, resume, then switch to non-P7 content and
  verify the ordinary parser is used.
- Repeat with FEL off. Check the existing 8.1 conversion.
- Test separate packages with an absent and an unloadable parser. Both must
  select 8.1 before Load and before the demux worker sends a packet.

A decoder error after playback has started is distinct from plugin load or
construction failure. The implementation does not replay a failed live
session automatically.

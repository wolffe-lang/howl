# Packaging howl

The released executable is installed only as `howl`, never as `curl`. The
Homebrew/AUR product descriptor `howl.json` follows the shared package-bin
schema. Its copy belongs under `packaging/products/` in the package generator
checkout, and production generation requires already published archives with
verified sidecars. The descriptor itself does not publish anything.

The PAX package site is separate. Use `stage-pax.py` with a pinned paxage
binary, the exact source archive and buildinfo from the build, and the digest
of an independently qualified static x86-64 PAX executable. A Linux release
asset is not a substitute for that qualification. Use the source digest and
length under the logical name `howl-source` in the paxage buildinfo, and archive
that source and its licence alongside the build record. Use the build's
recorded `SOURCE_DATE_EPOCH` for `--epoch`.

```sh
python3 -I packaging/stage-pax.py --pxg "$PXG" --binary "$PAX_HOWL" \
  --binary-sha256 "$PAX_SHA256" --source "$SOURCE_ARCHIVE" \
  --buildinfo "$BUILDINFO" --epoch "$SOURCE_DATE_EPOCH" --out "$NEW_STAGE"
```

The command requires a new output directory and emits a local unsigned
manifest, payload, buildinfo and manifest-bound site data for `howl-0.1.0-1`.
It verifies payload framing and inventory with paxage. It does not test PAX
execution, sign, add the package to a targets generation or update the site.

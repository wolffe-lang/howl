# howl

A clean-room HTTP command-line client written in wolf. The only language-level
dependency is wolf-std. The behavioral reference is a signed, digest-pinned curl
8.23.0 build, not a system curl.

## First light

This is an experimental HTTP/1.1 client for cleartext HTTP and a limited,
verified HTTPS subset. It is not a replacement for curl. It streams content-length, chunked and close-delimited
bodies to stdout or a file in bounded chunks, including binary data. The
measured malformed-framing cases (invalid lengths, chunk sizes or terminators,
early EOF, over-long lines and header blocks) fail with the reference's exit
status and message, and folded header lines are joined as it joins them. It supports `-o`,
`-O`, `-s`, `-S`, `-f`, `-i`, `-I`, `-H`, `-A`, `-D`, `-X` (the method word, sent
verbatim), `-L` with `--max-redirs` and `--post301`/`--post302`/`--post303`, `-e` (with
`;auto`), `--retry` with `--retry-delay`, `--retry-max-time`, `--retry-all-errors`
and `--retry-connrefused`, resumed downloads with `-C` (an offset, or `-` for the
output file's size) and ranges with `-r`, form posts with `-d`, `--data-ascii`, `--data-binary`, `--data-raw` and
`--data-urlencode`, `-G` (the data as the query of a GET), `-J` (with `-O`, the file named by the
reply's Content-Disposition), `--output-dir` and `--create-dirs`, several URLs with `-o`/`-O` paired in
order, `--remote-name-all`, `--no-remote-name` and `--fail-early`, `-K`/`--config` files and the default
`.curlrc`, option groups with `--next`/`-:`, `--url`, the `--no-` form of boolean options, URL and `-T` globbing
(`{a,b}`, `[1-3]`, `#N` in `-o`, `-g`), uploads with `-T` (a
file, or stdin sent chunked) and `--expect100-timeout`, `--connect-timeout`,
`-m`/`--max-time`, and an initial scalar
`-w` surface. Short flags can be bundled and their arguments attached or
separate. The remote-name rules retain percent escapes and handle trailing
slashes as the pinned reference does. A fully read reply can leave the
connection open for the next request to the same scheme, host and port.
HTTPS reuse also requires the same verification settings and no unread data;
see [HTTPS](docs/HTTPS.md#reusing-https-connections).

`--connect-timeout` bounds a dial; `-m`/`--max-time` gives an attempt one I/O
deadline across redirects, restarted for each retry. Each new dial takes the
smaller configured limit from its own start, matching the measured redirect
case. Zero disables a limit. Duration options share a leading-digit decimal
prefix grammar, including accepted trailing dots; see the documented
differences below. Name lookup is not inside the bounded dial, and separate
DNS-error reporting and retry rows remain unfinished.

```sh
tools/fetch-toolchain
tools/build
target/native/howl -sS -o page.html http://127.0.0.1:8080/page
```

`--help` and `--version` describe howl, not curl. Diagnostics use the invocation
basename. Supported builds record the verified compiler in `--version`. See
[exit statuses and file-output behavior](docs/EXIT-STATUS.md) before downloading
to an existing path. Ordinary named bodies are staged privately and replace a
regular destination only after success; `--no-clobber` picks a new name and
`--remove-on-error` has this same preservation guarantee. The exact approved identity and oracle-bug differences are documented
in [DIVERGENCES](docs/DIVERGENCES.md).

The initial write-out scalars include `http_code`/`response_code`, `http_version`,
`method`, `size_download`, `size_upload`, `size_header`, `num_headers`,
`num_connects`, `filename_effective`, `url`, `scheme`, `url.scheme` and
`urle.scheme` (fourteen scalars in total), with `url_effective`, `redirect_url`
and `num_redirects` for redirects `referer` for `-e` and `num_retries`. Literals, `%%`,
newline/carriage-return/tab escapes, `%{stderr}` and `%{stdout}` are handled.
Every other contracted variable or directive is refused by name with exit 2
before a connection; no empty or invented placeholder value is emitted.
[WRITEOUT](docs/WRITEOUT.md) assigns the exact remaining entries to the options
follow-up. Progress/verbose presentation is also explicitly not-yet; ordinary
reference comparisons use `-sS`, not an assertion about a default progress meter.

HTTPS fetches `https://` URLs over TLS 1.3, trusting the `--cacert` file, else
the file `CURL_CA_BUNDLE` or `SSL_CERT_FILE` names, else the system's bundle,
and `-L` follows redirects into or within `https://`, each TLS hop certified
for its own host. It refuses a redirect from HTTPS to HTTP before dialing the
target; [HTTPS](docs/HTTPS.md) states what it offers, what it refuses and what
it does not match yet. Other TLS options, HTTP/2,
compression, authentication, cookies and proxies are not implemented yet.
Multipart belongs to a later identity/state milestone and parallel transfers to
a later breadth milestone. Resume, when available, is by offset and is not an
integrity check. See [the explicit not-yet list](https://github.com/wolffe-lang/howl/blob/trunk/tests/not-yet.txt).

An internal, pure TLS policy module now tests protocol-offer/dispatch decisions
and diagnostics from explicitly qualified failure facts. The HTTPS slice uses
its diagnostic renderer; its protocol-offer decisions are not connected to the
CLI and make no HTTP/2 or TLS flag available. Its process
rows keep three successful oracle byte projections beside deliberate refusal
expectations; these are not live howl TLS interoperability or zero-wire-byte
measurements. See [the test scope](https://github.com/wolffe-lang/howl/blob/trunk/tests/tls/README.txt).

A separate pure plan layer keeps URL DNS/IP reference identity apart from Host
presentation and dial routing, selects root-source metadata, and compares cache
intent. It performs no file loading, directory scan or certificate validation.
Only measured cache/source transitions qualify; others remain explicitly
unqualified. This layer also leaves all TLS and routing CLI flags disabled.

## Installing

The [release page](https://github.com/wolffe-lang/howl/releases) has a prebuilt
archive for each of these platforms, with its SHA-256 in a file beside it:

| TARGET | Needs |
|---|---|
| `x86_64-unknown-linux-gnu` | Linux on x86-64 with glibc 2.34 or later and `libgcc_s.so.1` (the package is `libgcc-s1` on Debian and Ubuntu, `libgcc` on Fedora) |
| `aarch64-apple-darwin` | macOS 15 or later on Apple silicon |

Download `howl-VERSION-TARGET.tar.gz` and `howl-VERSION-TARGET.tar.gz.sha256`
into an empty directory. Check the archive before unpacking it:

```sh
shasum -a 256 -c howl-VERSION-TARGET.tar.gz.sha256   # Linux: sha256sum -c
tar -xzf howl-VERSION-TARGET.tar.gz
howl-VERSION-TARGET/howl --version
```

Then copy that `howl` to a directory on your `PATH`. Install it as `howl`, not as
`curl`. HTTPS also needs a CA bundle; howl finds the usual system ones, and
[HTTPS](docs/HTTPS.md#where-trust-comes-from) lists them.

The macOS executable is ad hoc signed. It carries no Apple Developer ID signature
and is not notarized. The SHA-256 file detects a damaged download; it is not a
signature. There is no archive for other platforms. The source build above also
has a pinned toolchain for Linux on arm64, which CI does not test.

## Tests and reproducible builds

The fixture listens only on loopback. Every ordinary row compares stdout,
stderr, exit status, output filenames/bytes and complete HTTP/1 request bytes.
Only the documented default User-Agent field is substituted. Explicit timeout
rows also check just the numeric diagnostic durations against a stated band;
all their other bytes stay exact, and actual stderr is retained in a duration
log. Separate policy rows hold intentional diagnostic differences without a
blanket normalizer.

```sh
tools/check-test
tools/build
tools/tls-policy-test
tools/tls-plan-test
tools/https-test
tools/oracle --only chunks-01
tools/oracle
tools/writeout-test
tools/capture-check
tools/mkhowl
tools/oracle --bin target/static/howl
tools/measure
```

Oracle staging runs inside `ci/Containerfile` at `/work`, whose packages all
come from one dated Ubuntu snapshot. The image is built with no network: every
package it installs is a file of `ci/oracle-inputs.lock`, named by its size and
SHA512 from Ubuntu's signed package indexes, which `ci/oracle-inputs` fetches
first from the first source that gives exactly those bytes (the Actions cache,
the archive's pool, Launchpad's librarian, the snapshot archive; the pool goes
first because it stayed fast and whole through the snapshot archive's outage of
December 2026). A file no source gives ends with `FETCH-FAILURE`, exit 75.
`tools/fetch-oracle`
checks the signed archive, signing fingerprint, six exact binary-library
packages, runtime library digests and final executable digest. Its upstream
source tree is build input only, never design reference. Stage downloads before
running rows with `--network none`. Give every container equal memory and
memory-swap limits and use a scratch HOME. The CI runner uses at most two CPUs
and 6 GiB per execution container.

`tools/mkhowl` builds the static x86-64 executable twice at the same paths,
compares digests, and rejects a dynamic ELF interpreter. `tools/measure`
streams a generated 4 GiB body to `/dev/null` and to a file, requiring peak RSS
below 32 MiB and checking the completed file. A small post-exec C test launcher
forks the measured program so Python's inherited RSS is not mistaken for the
program's peak; a control process's floor is recorded beside every take.
Unit programs run through wolf's test runner, an explicit checked run, a
compiled native binary and lupin.

Rows live in case families, one file each under `tests/cases/`. A row either
gets one literal reply on one connection, or follows a script: listeners on
127.0.0.1:18780 and :18781 answer each request with the script's next step and
record every request's bytes, listener and connection. Bytes a step sends after
its reply go in the same write, and a request that later arrives on that
connection is reported as a fixture error, not a client difference. Linux runs the actual
pinned oracle, and `tools/capture-check` requires its fresh captures, one per
family, to equal the committed `tests/captures/<family>.json` files byte for
byte (`tools/capture-check --write` regenerates them after a fixture change). A
family's capture names the fixture server's digest, its own case file's digest
and the oracle pin, so a change to one family leaves the others' captures
alone. macOS builds howl and replays those committed captures against the same
fixture, refusing any capture whose server, case file, script or oracle-pin
digest differs. The macOS file system ignores letter case, so no two row names
may be equal under case folding (`tools/fixture-test` refuses such a pair), and
each row's scratch directory is its name followed by a digest of it. Captures record
file modes, so every row runs under umask 022 whatever the runner's own umask is.
macOS's own curl is never an oracle. Linux-only full-device reference rows are
not described as native macOS measurements. CI has a Linux PR tier and a full
Linux/macOS tier for the `full-matrix` or `release-matrix` labels, scheduled runs,
trunk pushes and manual dispatches.

## Sources and licence

Protocol work follows RFC 3986 and RFC 9110/9112, curl's manual/help and black-box
observations. No curl, libcurl or other HTTP/TLS library implementation source
is used. Referenced owner-written code is cited where consulted.

GPL-3.0-or-later, with the additional training-data permission in
[LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA).

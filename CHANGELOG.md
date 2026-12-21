# Changelog

## 0.1.0 — 2026-12-20

This is the first experimental version. It offers a limited HTTP/1.1 command
line and verified TLS 1.3, not general curl compatibility. HTTP/2, proxies,
cookies, authentication options and automatic decompression are not included.

- Report the verified compiler pin from supported builds; list the accepted
  options and file-output limits in `--help`.
- Refuse a redirect from HTTPS to HTTP before opening its target; there is no
  opt-in in this version.
- Publish ordinary named downloads only after a successful transfer. Preserve
  overwrite of regular destinations on success, and support `--no-clobber`,
  `--clobber` and `--remove-on-error`. Refuse final symbolic links for ordinary
  replacement; stdout, explicit resume and header logs still stream.
- Require authenticated TLS shutdown to end a close-delimited HTTPS body. A bare
  transport EOF in such a body is exit 56.

- Reuse HTTPS connections for the same origin and trust policy after a fully
  read reply. `%{num_connects}` counts only new dials. An old socket that
  closes can cause one fresh send of a bodyless GET or HEAD before any reply
  byte; POST and partial replies are not replayed automatically.

- `https://` without `--cacert` trusts the file `CURL_CA_BUNDLE` names, else the
  one `SSL_CERT_FILE` names (an empty variable skipped), else the system's
  bundle: `/etc/ssl/cert.pem` on macOS; elsewhere the first present of the
  Linux distributions' places, then PAX's DER bundle
  `/etc/ssl/certs/ca-roots.der`. A named file that cannot be used exits 77 as
  an unusable `--cacert` file does, no bundle at all exits 77 by name, and
  `SSL_CERT_DIR` without `--cacert` is refused by name. A TLS 1.2-only server's
  refusal, exit 35, is pinned beside the oracle's fetch.

- `-L` follows a redirect into `https://`, from `http://` or `https://`: each
  hop opens its own TLS connection, certified by its own URL's host with the
  `--cacert` anchors, and its refusals exit as a first URL's do. A target with an IP-address host is refused by name before any
  connection to it. `%{scheme}` and `%{urle.scheme}` print the effective URL's
  scheme and `%{url.scheme}` the given URL's, so `https` for an `https://` URL.

- An `https://` URL never takes a kept cleartext connection to the same
  host and port, and a redirect that changes only the scheme drops custom
  `Authorization`, `Cookie` and `Host` fields, as the reference does. Before,
  two URLs or a redirect between `http://` and `https://` on one port could
  carry an https request, or those fields, in cleartext.

- Fetch `https://` URLs over TLS 1.3 with the bundled standard library's
  client. A refused certificate exits as the
  reference does (60 for an unknown issuer, a wrong host, an expired or a
  not-yet-valid leaf; 77 for an unusable bundle) with a one-line stage and
  reason. An IP host is refused by name.
  docs/HTTPS.md is the contract and tools/https-test its rows.

- Add internal TLS identity/root-source/cache plans and twelve reference
  projections. Preserve provenance, distinguish unread from malformed bundles,
  and leave unmeasured transitions unqualified. No TLS or routing flag is enabled.

- Add a pure internal TLS policy/diagnostic seam with native, checked and
  interpreter rows, process-level byte checks and three preserved oracle
  success/refusal pairs. Keep ambiguous legacy facts unqualified. This does
  not enable HTTPS, HTTP/2 or TLS options in the CLI.

- Add `--connect-timeout` and `-m`/`--max-time`, with bounded dials and one
  standard-library deadline across each attempt's redirects, reads and writes;
  restart it for a retry and clear old budgets on reused unbounded sockets.
  Preserve partial output, write-out, timeout notices and retry behavior.
- Give all five duration options one bounded decimal-prefix grammar, accept
  trailing dots as a documented difference, and retain each actual option
  spelling in errors. Pin the oracle's bytes beside independent policy rows.
- Exercise held dials, drips and stalled uploads in the loopback fixture;
  compare only explicitly band-checked diagnostic durations structurally,
  retaining raw stderr. Classify a write I/O failure after its maximum-time
  deadline as timeout, matching the measured stalled-upload cases.

- Pin wolf 0.2.43 and its bundled standard library, with bounded connects
  and deadline helpers available for the timeout work. Keep the release's
  paired lupin 0.1.63 and test the bundled deadline surface in every unit tier.

- Add cleartext HTTP/1.1 GET/HEAD with bounded streaming, ordered request
  fields, raw header output and measured remote filenames.
- Match the oracle on malformed framing: bare-LF line endings, opaque reason
  phrases, Content-Length validation and lists, chunk-size limits and
  extensions, chunk terminators and EOF inside headers or chunked bodies.
- Build the CI image from one dated Ubuntu snapshot so its exact oracle
  library packages cannot disappear from the live archive.
- Scan public text by walking the tree, so the check needs no git in the CI
  container, and run the macOS leg on a supported runner label.
- Retry each snapshot package fetch with growing pauses and a time bound per
  attempt, report a mirror that never answers as a fetch failure (exit 75)
  rather than a gate verdict, give the image step a timeout that outlasts that
  ladder, and cache the CI image by its recipe.
- Show an empty status field quoted in the malformed-status diagnostic.
- Fail a unit whose checked run traps. `wolf conform-run --checked` exits 0
  even then, so the checked tier could not fail before and its earlier passes
  judged nothing; a control unit that always traps now proves every tier.
- Refuse a status code that is not exactly three digits, `2000` included,
  and publish the oracle's bytes for fifteen such tokens.
- Retry transient failures with `--retry`, `--retry-delay`,
  `--retry-max-time`, `--retry-all-errors` and `--retry-connrefused`: the
  measured backoff, Retry-After and budget rules in one pure scheduling
  function, the notices word for word, and `num_retries`; refuse `-T -` with
  `--retry` as not yet.
- Send `-e`/`--referer` after Accept, and with `;auto` name the previous URL,
  without its fragment, on each request after a redirect; report `referer`.
- Follow redirects with `-L`, `--max-redirs` and `--post301`/`--post302`/
  `--post303`, resolving each Location against the URL it came from and
  keeping custom Authorization, Cookie and Host fields on the first host and
  port; report `url_effective`, `redirect_url` and `num_redirects`. A custom
  Host field takes the Host position, and keeps the case it was given in.
- Upload a file or chunked stdin with `-T`, appending the file name to a
  directory URL, and wait for a 100 reply before a body over 1 MiB or of
  unknown size; refuse `-T` of a directory, `-T .` and `-T` globs as not yet.
- Post `-d`, `--data-ascii`, `--data-binary`, `--data-raw` and
  `--data-urlencode` data, or send it as a query with `-G`; warn when `-d`
  meets `-I`; accept `--no-progress-meter`.
- Send the `-X`/`--request` method word verbatim, report it in
  `%{method}`, and follow option errors with the usage line.
- Serve scripted rows from two loopback listeners sharing one ordered
  script, recording every request with its body and connection, and capture
  each case family on its own.
- Keep each row's scratch directory and diff file apart on a file system that
  ignores letter case, and refuse two row names equal under case folding.
- Run every fixture row under umask 022, so captured file modes never depend
  on the runner's umask.
- Name an `-O` file from a reply's Content-Disposition with `-J`
  (`--remote-header-name`), as measured: the first lower-case `filename=`, its
  directory part dropped, refused with exit 23 when empty or already present;
  and save a retried `-J` download under the name the retry's reply gives.
- Join `--output-dir` to the `-o`, `-O` or `-J` name with a slash, as given,
  and with `--create-dirs` make the missing directories of the output and `-D`
  paths, mode 0750 less the umask, before any connection. A file that cannot
  be opened is curl's warning and exit 23 with the size of the first write;
  a directory that cannot be made stops the transfer before any request.
- Expand URL and `-T` globs as curl does: brace lists, padded and stepped
  number and letter ranges, escapes and named globs, lazily and with no limit,
  the last set varying fastest and an upload glob slower than the URL's;
  substitute `#N` and `#<name>` in `-o`; refuse a bad glob with curl's
  position and caret; take `-g`/`--globoff`.
- Reuse a connection a reply leaves open for the next request to the same
  host and port, across URLs, option groups, globs, redirects and retries, as
  curl does: send a request again on a new connection when a kept one has
  closed, resend without Expect after a 417, say HTTP/1.0 after an HTTP/1.0
  reply, and count only new connections in `num_connects`.
- Join folded header lines as curl does, a continuation arriving in a later
  read included, and refuse a status or field line of 102,400 bytes (exit
  100), a trailer line of 4,096 (exit 100) and a header block past 307,200
  bytes (exit 56) with curl's messages; read past chunk-size lines of any
  length.
- Send a fixture step's stray bytes with its reply in one write of at most
  512 bytes, and report a request that arrives on that connection afterwards
  as a named fixture error, so a late arrival cannot pass for a client fault.
- Read config files with `-K`/`--config` and the default `.curlrc`
  (`$CURL_HOME`, `$XDG_CONFIG_HOME`, `$HOME`; off when `-q` or `--disable`
  comes first) with curl's line syntax, quoting, warnings and errors; start
  option groups with `--next`, `-:` or a file's `next`, with `--fail-early`
  and `-s` reaching every group; accept `--url` and the `--no-` form of
  boolean options. Number config lines physically (a deliberate difference),
  refuse config options not built yet by name, and
  send a chunked upload's Transfer-Encoding before the custom fields.
- Read every option from one table and run the command line as option groups,
  with no change a user can see; config files and `--next` will use both.
- Pair `-o`, `-O` and `--no-remote-name` with several URLs in order, name the
  rest with `--remote-name-all`, warn about extra output options, and stop at
  the first failure with `--fail-early`; otherwise exit with the last URL's
  status. One `-D` file, created before the first request, collects every
  URL's header blocks; `-D %` is stderr. Report `urlnum` and `content_type`,
  the final reply's type after a redirect (a deliberate difference).
- Differ from curl on purpose in four places, each with curl's bytes kept as a
  pinned row: a 206 without Content-Range while resuming exits 33; `-r` with
  `-T` is refused as unsupported; a retry that would resend stdin exits 65; and
  a directory given to `-T` fails as a missing file does.
- Resume with `-C`/`--continue-at` from an offset or the output file's size,
  appending what a 206 continues and stopping with exit 33 when a reply cannot
  continue the file, and send `-r`/`--range` values as given; refuse a 206
  without Content-Range while resuming, and `-r` with `-T`, as not yet.
- Add the signed curl 8.23.0 oracle, exact library identities and loopback-only
  byte captures, committed and checked against a fresh capture on Linux, with
  native macOS replay of those captures rather than a system oracle.
- Add the explicit write-out surface/refusal table and published diagnostic
  differences, without claiming the remaining M1 features.
- Gate checked/native/interpreter units, native/release/static comparisons,
  deterministic static builds and four-GiB peak-memory rows.

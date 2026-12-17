# Module map

`argv -> options -> URL -> ordered request -> HTTP/1 framing -> bounded sink`

- `src/howl.lu`: entry point, invocation-named diagnostics, output ownership and
  initial write-out formatting. It contains no TLS or compression implementation.
- `src/options/`: one table of every option howl accepts (its long name, short letter and whether it takes a
  value) with one handler per option, explicit not-yet refusals for the rest, and the command line as option groups.
  `Options` separates HEAD, header inclusion, fail policy, sink naming and the
  ordered custom field list. All five duration options use one bounded
  decimal-prefix parser, covered by `src/options_test.lu`; the published dot
  policy and literal short/long diagnostic spellings have their own rows.
  Later CLI expansion must preserve those distinctions.
- `src/glob/`: URL and `-T` glob patterns parsed into literal pieces and sets, with curl's errors and positions,
  and expanded one member at a time, never as a whole list.
- `src/url/`: cleartext endpoint parsing, RFC dot-segment removal and measured
  remote filename extraction. Escaped separators remain escaped. IPv6, userinfo
  and complete error grammar remain explicitly unfinished.
- `src/retry/`: the retry schedule as one pure function (attempt, delay,
  Retry-After, elapsed time, budget), the Retry-After reader and the notice
  wording; no clock or sleep, so every measured schedule is a unit test.
- `src/tls_policy/`: pure TLS offer/dispatch and diagnostic data, not linked
  into the current CLI. Categories are howl-owned facts, not std stage IDs.
  Unknown/legacy-ambiguous facts stay unqualified, not guessed35/60/56 errors;
  ordinary omission selects HTTP/1.1, while TLS prior knowledge requires h2.
  No TLS parser, verifier, clock or transport. `src/tls_policy_driver.lu` is a
  test-only process seam with explicit injected facts, never a second client.
- `src/tls_plan/`: pure URL reference/Host/route separation, root-source and
  unread/loaded-file plans, indexed-name syntax and owned cache candidates.
  No std TLS records, filesystem I/O, verifier or live pool. ASCII origin case
  folds for cache comparison but final dots and store path spelling do not;
  only measured provenance transitions qualify. The test-only driver and
  `tools/tls-plan-test` compose these facts with twelve exact byte projections
  and unchanged real CLI refusal checks. No HTTP/2 or TLS feature activation.
- `src/http1/`: request field ordering, status/header parsing, informational
  responses, content-length/chunked/EOF body framing and typed failures.
  `Result` carries counters, never a body. Each network body read and output
  write lives in a short scratch region. Only scalar counters cross that region;
  a payload-carrying error is constructed after leaving it. Connections go
  through std.net's `Socket`; one a reply leaves open waits in a pool, keyed
  by scheme, host and port. An HTTPS entry carries the live TLS client and
  also keys on its verification settings and trust-file snapshot. The pool
  is closed at exit. A borrowed `Wire` facade
  carries the attempt's end from `std.time` and re-arms `std.net` before every
  read and write; it never closes the socket itself. A new dial uses
  `std.net.connect_within` when bounded, and a later unbounded transfer clears
  any old socket budget. Each field line is held until
  the next one shows whether it is a fold, so a continuation joins the line
  before it; status, field and trailer lines and the header block have the
  reference's measured limits.
- `tests/fixture.py`: raw-socket loopback servers and the row harness. A plain
  row gets one literal reply on one connection; a scripted row is served by
  listeners on 127.0.0.1:18780 and :18781 that share one ordered script and
  record every request's head and body with its listener and connection, so
  redirects, retries, uploads and connection reuse are compared byte for byte.
  A step's stray bytes leave with its reply in one write of at most 512 bytes,
  and a request that later arrives on that connection is a named fixture error.
  Body fixtures are small; the independent memory generator never stores 4 GiB.
  Each row runs under umask 022, or the row's own `umask`, since its captured
  files carry their modes. A filled listener on :18783 holds a dial; scripted
  drips and steps that never read a body exercise absolute read/write bounds.
  Only a row's explicitly named duration digits are band-checked and replaced
  in its capture, with the raw stderr kept in `target/timeout-durations.jsonl`.
- `tests/cases/`: one file per case family, each with its `cases()`. Row names
  stay distinct under case folding, and a row's scratch directory and diff file
  carry a digest of its exact name, so macOS's case-blind file system keeps them apart.
- `tools/oracle`: the pinned Linux oracle or strict immutable-capture replay.
- `tests/captures/`: the pinned oracle's committed byte captures, one per family, replayed on
  macOS; `tools/capture-check` holds them equal to a fresh Linux capture.
- `tools/policy-test`, `tools/parser-test`: separate exact oracle/policy outputs
  for published differences; they do not weaken ordinary byte comparisons.
- `tools/https-test`, `docs/HTTPS.md`: the first HTTPS slice's rows against a local TLS 1.3 server and a
  fresh test PKI, with the pinned curl on the same server where it exists.
- `tools/tls-policy-test`, `tests/tls/`: immutable projections of three oracle
  successes, independent argv/data integrity guards and separate pure-process
  refusal pairs. Exercises invocation names/streams and unchanged real CLI
  refusals. It performs no live TLS or independent HPACK decode; projections
  are not re-labelled fresh captures. The `tls-policy` leaf runs on both hosts.
- `tools/fixture-test`: named checks of the scripted server, the row plan and
  stale-capture rejection, driven by a raw-socket client without curl or howl.
- `tools/check-test`: checked, native and interpreter unit execution. A checked
  run is judged by its verdict, since it exits 0 even when the program traps;
  `tests/units/trap_control.lu` traps on purpose and must fail in every tier.
- `tools/retry-timing`: the gaps between a retry row's requests against a band
  of [nominal, nominal + 0.1 s]; the bytes of the same rows are `tools/oracle`'s.
- `tools/mkhowl`, `tools/measure`: deterministic static builds and streaming RSS;
  `tests/rss-child.c` is only a small measurement launcher, not application code.
  The control row records the post-exec fork's floor separately from the
  launcher's inherited high-water mark.
- `tools/public-text`: walks the tree, skipping `.gitignore`'s output, so it
  scans the same files in a checkout, an exported tree or a container without git.
- `ci/oracle-inputs` fetches every `.deb` the CI image installs, each by the size
  and SHA512 `ci/oracle-inputs.lock` gives from Ubuntu's signed indexes, from the
  Actions cache, the archive's pool, Launchpad's librarian or the snapshot, and
  names a file no source gives as a fetch failure (exit 75);
  `ci/oracle-image` restores the CI image from the cache or builds it with no
  network and saves it. Their rows are `ci/oracle-inputs-test.py` and
  `ci/oracle-image-test.py`.
- `tools/gate`: named leaves with every exit visible; failed dependencies remain
  red, not successful skips. `ci/Containerfile` supplies oracle build tools;
  `.github/workflows/ci.yml` selects the Linux PR or full Linux/macOS tier,
  and its plan line names the event, action, label and labels it chose from;
  `ci/plan-test.py` runs the plan step's own script for its rows.

## Buffer model

Body reads are capped at 65,536 bytes. The body is passed to the sink inside the
same short region and is not retained in a response object. Header and chunk
lines have finite metadata bounds. The `framing-*` rows hold the measured
acceptance rules for line endings, Content-Length values and lists, chunk-size
digits and extensions, chunk terminators and early EOF; the `fields` family
holds the measured status, field, trailer and block limits. Generated large-body
rows use a fixed 65,536-byte fixture block and retain only counts/RSS/results.

## Extension boundaries

The HTTP/2 engine must consume an ordered request description and emit response
metadata/body events, not own CLI parsing. TLS must come exclusively through
reviewed wolf-std client APIs. Redirects and retries must distinguish operation,
explicit verb, replayable body, origin eligibility and sink rewind behavior.
Neither a whole-body response object nor copied TLS code is an acceptable join.
The current small HTTP/1 seam will be reviewed with those consumers before being
advertised as a frozen general M1 API.

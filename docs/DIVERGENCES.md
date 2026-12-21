# Deliberate differences

Howl matches the pinned curl 8.23.0 build unless an entry below says otherwise.
Each corrected oracle bug has both a reference row preserving curl's bytes and
an independent policy row preserving howl's bytes. These are exact differences,
not permission to normalize arbitrary diagnostics.

## Invocation names

Curl uses a fixed name, even when invoked through another symlink:

```
curl: (52) Empty reply from server
```

Howl uses the basename of argv[0]. The same response produces:

```
howl: (52) Empty reply from server
```

Invoked as `curl`, howl prints `curl:`. Invoked as `other-client`, it prints
`other-client:`. `tools/policy-test` pins all three oracle aliases in
`oracle-fixed-prefix-*` and all three howl aliases in `invocation-prefix-*`.
The ordinary byte-comparison harness invokes both programs as `curl`.
Help, manual and version descriptions are howl's own, not copied curl prose.

## Failed named downloads do not replace a destination

The pinned curl writes into an ordinary named file as it receives data. A
short body or expired deadline can leave it partial; `--remove-on-error`
removes the failed file even if it existed before the transfer started. Howl
stages the ordinary body separately by default and installs it only on
success. After either failure an old destination stays byte for byte, or a new
destination is absent. A final symbolic link is refused instead of opening its
target for output. Successful replacement still clobbers a regular destination
unless `--no-clobber` was requested. Stdout, explicit resume and header logging
are not transactional. `tools/output-test` checks independent curl and howl
projections; the unchanged timeout, trailer and write-out captures compare
every byte except for the explicitly named partial output records that howl
does not publish. In `writeout-filename_effective-truncated`, both programs
print `body` as `%{filename_effective}` and exit 18; only curl leaves the
partial file `body`. The write-out name on failure is not proof that a file
was published.

## One prefix on output failure

For an HTTP body written to `/dev/full`, the oracle returns 23 and prints these
exact stderr bytes (the final newline is significant):

```
curl: curl: (23) Failed writing body
```

Howl returns the same exit 23 but prints:

```
NAME: (23) Failed writing body
```

`NAME` is the invocation basename. The duplicate prefix is an oracle diagnostic
bug, not a useful output policy. `oracle-full-disk-double-prefix` preserves the
oracle's doubled bytes; `single-write-prefix-*` preserves howl's single prefix.
Neither body bytes nor the exit status are relaxed. The full-device witness is
Linux-specific; it is not claimed as a native macOS full-device measurement.

## Malformed status versus HTTP version

For `HTTP/1.1 XYZ Test` or `HTTP/1.1 20 Test`, the oracle returns 1 and prints:

```
curl: (1) Unsupported HTTP/1 subversion in response
```

The version is valid; the status token is malformed. Howl retains exit 1 but
prints, respectively:

```
NAME: (1) Malformed HTTP status code: XYZ
NAME: (1) Malformed HTTP status code: 20
```

Two spaces after the version (`HTTP/1.1  200 Test`) leave the status field
empty. The oracle prints its subversion diagnostic; howl shows the empty field
quoted, so the message still names what was wrong:

```
NAME: (1) Malformed HTTP status code: ""
```

The same distinction applies after HTTP/1.0. An invalid minor version retains
curl's subversion diagnostic; an unsupported major retains curl's version
diagnostic. `tools/parser-test` pins the oracle and howl outputs separately over
all sixteen combinations of the measured version/status matrix, and the empty
field as `response-empty-status-field`. It also holds `%{response_code}` as
`000` on these failures. No exit-8 remapping is made.

## A status code is exactly three digits

RFC 9112 section 4 defines the status code as three digits, followed by a
space before the reason phrase. The oracle reads the first three characters
of the token as the code and ignores whatever follows them. Howl refuses any
token that is not exactly three digits, with exit 1, the token named, and
`%{response_code}` `000`:

```
NAME: (1) Malformed HTTP status code: 2000
```

The oracle's bytes for each measured token, after `HTTP/1.1`, with a two-byte
body and `-w '\n%{response_code} %{http_code}\n'`:

| Token | Oracle exit | Oracle stderr | Oracle stdout |
| --- | --- | --- | --- |
| `2000`, `2001`, `20000`, `200a`, `2000a`, `200.0` | 0 | none | `OK\n200 200\n` |
| `2019` | 0 | none | `OK\n201 201\n` |
| `3020` | 0 | none | `OK\n302 302\n` |
| `4040` | 0 | none | `OK\n404 404\n` |
| `5000` | 0 | none | `OK\n500 500\n` |
| `9999` | 0 | none | `OK\n999 999\n` |
| `1000` | 8 | `curl: (8) Invalid status line` | `\n100 100\n` |
| `1999` | 8 | `curl: (8) Invalid status line` | `\n199 199\n` |
| `0200` | 1 | `curl: (1) Unsupported response code in HTTP response` | `\n020 020\n` |
| `0999` | 1 | `curl: (1) Unsupported response code in HTTP response` | `\n099 099\n` |

The oracle also follows a `3020` response with a `Location` field as a 302
redirect, and `-f` turns `4040` into exit 22. Howl prints the malformed-status
diagnostic for every one of these tokens. `tools/parser-test` pins `2000` after
HTTP/1.1 and HTTP/1.0 in its version and status matrix, and the other fourteen
tokens as `oracle-status-token-*` and `howl-status-token-*`.

## Connection-refusal duration

For the fixed loopback refusal row, the diagnostic remains exactly
`NAME: (7) Failed to connect to 127.0.0.1:18782 after N ms: Could not connect to server`.
`N` is the actual nonnegative monotonic duration rounded down to milliseconds.
The named `connect-refusal-duration-ms` comparison checks only that numeric field
structurally (bounded by the row's deadline); every other byte, stdout `000` and
exit 7 remains exact. `tools/connect-test` holds both programs' refusal classes.
The same holds for a refusal inside a redirect chain (`-L` to a refused port)
or a retry (`--retry` with and without `--retry-connrefused`): those rows are in
`tools/connect-test` with the oracle's bytes pinned, not in the byte families,
because loopback load can move `N`.
No arbitrary stderr, address, status, or body normalization is permitted.

## User-Agent

The default User-Agent is `howl/0.1.0` instead of `curl/8.23.0`. The request
comparison substitutes this one field value only. Custom header values and
header order remain byte comparisons. No other request field is normalized.

## HTTPS redirects to cleartext

With `-L`, the pinned curl follows an HTTPS redirect to HTTP. Howl refuses it
with exit 1 and `NAME: (1) HTTPS-to-HTTP redirect refused` before opening the
cleartext connection. This also means no automatic Referer or request body is
sent to that target. The rule does not prevent a separate `http://` URL
explicitly listed by the user. `tools/https-test` retains both clients'
results, including the connection trace, in the three HTTPS-to-HTTP rows.

## Redirect targets howl cannot follow yet

A target with user information stops with exit 2 and
`not yet implemented: credentials in a redirect target`, without printing the
credential; the oracle sends it as Basic authorization. An `https://` target is
followed, but meets the refusals a first `https://` URL meets: with an
IP-address host, or with `SSL_CERT_DIR` set and no `--cacert`, it stops with
exit 2 and the same `not yet implemented` line before any connection to it,
where the oracle starts a handshake (docs/HTTPS.md). Each has a howl-only row in `tools/policy-test` or
a row in `tools/https-test` with the oracle's result beside it, until those
features land.

## Trust that howl does not read yet, and TLS 1.2

With no `--cacert`, a set `SSL_CERT_DIR` stops an `https://` transfer with exit
2 and `not yet implemented: SSL_CERT_DIR` before any connection; the oracle
reads it as a directory of hashed certificates beside its bundle. howl reads
no such directory yet, and would otherwise trust less than the oracle without
saying so. A server that speaks only TLS 1.2 is refused with exit 35 and
`TLS handshake failed: handshake_failure`; the oracle negotiates TLS 1.2. The
bundled library speaks TLS 1.3 only and does not report which alert the server
sent. Both have a row in `tools/https-test` with the oracle's result beside
howl's (docs/HTTPS.md).

## A Retry-After that ends exactly at the retry budget

With `--retry-max-time`, howl stops retrying at once, with the oracle's warning,
when a `Retry-After` would end past the budget, and still waits when it would
end exactly at it. The oracle answered that exact case both ways: with
`Retry-After: 2` and `--retry-max-time 2`, its runs stopped in every capture
and in two of three runs within one gate take, and retried in the third. That
fits stopping only past the budget, with its elapsed time counted in whole
milliseconds (a reply in under one millisecond leaves it exactly at the budget). No byte row sits at that boundary; the unit test of the
scheduling function covers both sides of it.

## Stdin uploads on a retry

curl, retrying an upload read from stdin, sends the second request with an
empty body, because stdin has already been read, and exits 0, so the server
receives nothing and the command reports success. Howl stops where the retry
would send stdin again, before any retry notice, with exit 65 and `seek callback
returned error 2`, the line curl itself gives when a redirect would resend
stdin. An upload from a file is still sent again, whole, on a retry.

## A retried `-J` download

curl, downloading with `-OJ --retry` when the first reply fails (a 503, say)
and the retry succeeds with a Content-Disposition name, exits 23 `client
returned ERROR on write of N bytes` and leaves an empty file named after the
URL: it had opened that file for the failed reply's body and cannot switch to
the name the retry gave. With `-f`, where the failed body is never written,
curl saves the retry's reply under its name and exits 0. Howl does that in every
case: the retry's reply is the transfer, so it is saved under the name it gives,
the file the failed attempt wrote is removed, and the exit status is 0.

## A directory as the upload

curl, given a directory with `-T`, sends a request with an empty body and exits
0. Howl fails before connecting, as it and curl do for a file that does not
exist: `cannot open '<name>'`, the usage line, and exit 26 with `Failed to
open/read local data from file/application`.

## A 206 without Content-Range while resuming

curl, resuming into an existing file with `-C -`, takes a 206 reply that names
no range, writes nothing and exits 0, so the file looks complete when it is
not; resuming to stdout with `-C N`, it exits 33 for the same reply. Howl exits
33 in both cases with curl's line, `HTTP server does not seem to support byte
ranges. Cannot resume.`, and leaves the file as it was: a reply that does not
say which bytes it carries cannot be checked against what was asked for.

## `%{content_type}` after a redirect

curl, following a redirect with `-L` whose reply has a Content-Type to a reply
that has none, reports the redirect's type in `%{content_type}` (`r/r` after a
302 carrying `Content-Type: r/r`). The manual describes the variable as the
type of the requested document. Howl reports the final reply's Content-Type,
empty when it has none; when the final reply has one, both report it.

## Config file line numbers

curl numbers a config file's lines by counting only the lines that hold an
option, so an unknown option on the third line, after a comment and a blank
line, is reported as `cfg:1`. Howl reports the physical line, `cfg:3`, so the
number leads to the line. Both skip comments, indented ones included, and both
report an indented option as an unknown option with an empty name.

## A range with an upload

curl, given `-r` with `-T`, sends the range as `Content-Range: bytes <range>/<file
size>` but sends the whole file as the body, so the field and the body disagree;
from stdin the field is not even well formed (`bytes 1-/-1`). Howl refuses the
combination before connecting, with exit 2 and `ranged uploads are not supported
(-r with -T)`.

## Duration values with a dot and no following digit

All five duration options (`-m`/`--max-time`, `--connect-timeout`,
`--retry-delay`, `--retry-max-time` and `--expect100-timeout`) share one
prefix grammar: leading decimal digits, an optional dot and decimal digits,
then an ignored suffix. Milliseconds are truncated. Thus `1.`, `1.s`, `1..5`
and `1.,5` mean one second, `10.` means ten, and `0.` and `00.` mean zero.
Zero disables the connect or maximum-time limit, selects the default retry
backoff or the default one-second Expect wait, and leaves retry time unlimited.

curl accepts suffixes such as `1s`, `1,5`, `1.5.5` and `0x10`, but refuses a
dot without a digit immediately after it, with exit 2 and these exact lines
when invoked with `--max-time 1.`:

```
curl: option --max-time: too large number
curl: try 'curl --help' or 'curl --manual' for more information
```

With `-m 1.` the first line names `-m`; each other option names its actual
long spelling. Howl accepts these values for all five options rather than
making the prefix grammar depend on the character after a dot. The three
older duration options already accepted `1.` and `0.`; that same behavior is
now explicit and covered for every option. Both programs still refuse no
leading digit or whole seconds past `9223372036854774`.

`tools/policy-test` pins all 42 oracle spelling/value refusals in
`oracle-duration-dot-*` beside the independent `howl-duration-dot-*` rows.
The `howl-maxtime-trailing-dot`, `howl-maxtime-frac-only`,
`howl-connect-trailing-dot` and `howl-connect-zero-dot` rows also check what
one second and no limit do, rather than only parsing them.

## Timeout diagnostic durations

Only the numeric `N` field of these messages is structural:

```
NAME: (28) Connection timed out after N milliseconds
NAME: (28) Operation timed out after N milliseconds with 0 bytes received
NAME: (28) Operation timed out after N milliseconds with 3 bytes received
NAME: (28) Operation timed out after N milliseconds with 3 out of 10 bytes received
```

For each occurrence, `N` must be at least its row's limit and at most that
limit plus 1,000 milliseconds; every other byte, status, partial output,
write-out and recorded request stays exact. Connection time counts from the
dial's start; operation time from the attempt's start. A retry starts another
attempt and another maximum-time deadline. The fixture retains actual stderr
in its duration log before replacing only these checked digits in captures.
With `-L -m`, curl may notice the limit at its next wake-up while howl's reads
stop at the deadline; both measured durations remain inside this same band.

## A write error after the maximum-time deadline

When a socket write reports a general I/O failure after the `-m` deadline
has passed, howl reports the timeout, exit 28, rather than the I/O failure.
This matches curl's bytes for a stalled file upload, a data post and chunked
stdin, each with a server that never reads the body:

```
NAME: (28) Operation timed out after N milliseconds with 0 bytes received
```

The standard library's write budget answers `io`, not a typed `timeout`, so
the elapsed deadline decides the classification; a real I/O error coinciding
with that deadline is also reported as timeout. This rule is stated at the
write call and pinned by `oracle-expired-write-*` and
`howl-expired-write-*` in `tools/policy-test`. It does not change a failure
that arrives before the deadline.

## Matched ambiguities and quirks

These are not divergences, and remain discoverable here:

- Decimal duration syntax requires a leading digit: `0.1` is accepted while
  `.1` is rejected. The decimal prefix is used and a suffix ignored: `1s` and
  `1,5` are one second, `1.5.5` is 1.5 seconds and `0x10` is zero.
- Resume is by byte offset, not content verification. While resuming, any reply
  but a 206 or a 416 whose length equals what the file already holds ends the
  transfer as complete, exit 0, even when a server ignored the Range; a 416 ends
  it the same way. A 206's Content-Range is refused only when its first position
  parses and differs from the offset. No integrity guarantee is implied.
- A trailing-slash remote name uses the last directory or `curl_response`;
  percent escapes are not decoded for `-O` filenames.
- Retries treat 408, 429, 500, 502, 503, 504, 522 and 524 as transient, as the
  manual lists, and wait 1, 2, 4 seconds and so on. The ten-minute cap on that
  backoff is the manual's; no row has measured it.
- An upload of more than 1,048,576 bytes, or of unknown length, sends
  `Expect: 100-continue`; smaller uploads do not. The body waits up to one second
  (`--expect100-timeout`) for a reply: a 100 or no reply sends it, and a final
  response in its place ends the transfer with that response.
- On a redirect, explicit Authorization, Cookie and Host fields are kept for the
  first URL's scheme, host and port, the host compared without case. They are
  dropped when the scheme, the host or the port changes, and sent again when the
  chain returns, as measured; a dropped Host field is rebuilt from the URL.
- With three initial fields followed by one chunked trailer, `num_headers`
  reports `1`, the last field block. The manual says “the number of response
  headers in the most recent request (restarted at each redirect).” The wording
  does not clearly specify trailers, so the measured value is provisionally
  matched, not corrected. `size_header` includes that trailer's nonempty line,
  but not its final empty line. The write-out framing rows preserve both values.

Runtime-dependent timing/endpoint fields and TLS-specific refusal names have
separate, narrowly typed comparison contracts when those features arrive. They
are not a blanket stderr, write-out, or JSON normalization rule, and neither
HTTP/2 nor compression is part of this release.

# HTTPS

What howl does with an `https://` URL, what it refuses, and where it differs
from curl. The tables list the cases `tools/https-test` checks. Each runs
against a local TLS server on 127.0.0.1 with test certificates made fresh for
each run; no case reaches the public internet.

## What howl offers

- `https://HOST[:PORT]/…` with HOST a DNS name; the default port is 443. The
  Host field follows the cleartext rules (the port appears only when it is not
  443).
- TLS 1.3 only, one cipher suite (TLS_CHACHA20_POLY1305_SHA256), one key
  exchange group (X25519), and the six CertificateVerify schemes the bundled
  standard library verifies: ed25519, ecdsa_secp256r1_sha256,
  ecdsa_secp384r1_sha384 and rsa_pss_rsae_sha256/384/512. No ALPN is offered;
  the reply is read as HTTP/1.1. SNI carries the URL's host in lower case.
- Trust comes from one file of trust anchors (see "Where trust comes from"):
  `--cacert FILE` when given (the last one wins), else the file named by
  `CURL_CA_BUNDLE`, else by `SSL_CERT_FILE`, else the system's bundle. A PEM
  file holds one or more `CERTIFICATE` blocks, each one a trust anchor.
- The server's chain must reach one of those anchors, every certificate must be
  inside its validity window at the current UTC time, and a subjectAltName
  dNSName of the leaf must match the URL's host (RFC 9525: case-insensitive, a
  wildcard only as the whole left-most label, no common-name fallback). The
  CertificateVerify signature and the server Finished must verify. Until all of
  these pass, no HTTP byte is sent.
- The request, the reply and every cleartext option that applies to them
  (`-o`, `-i`, `-I`, `-D`, `-H`, `-w`, `-f`, …) behave as on `http://`.

## What howl promises on the same fixture as the reference curl

For the rows in this table, exit codes and stdout match the pinned curl
8.23.0 on the same server, PKI and argv. The diagnostic text is howl's own one-line stage and reason, never a
copy of an OpenSSL verify string: howl does not run OpenSSL, so it does not
claim an OpenSSL result. NAME is the invocation's basename.

| Row | Fixture | curl (pinned) | howl |
|---|---|---|---|
| good fetch | leaf for `localhost` under the `--cacert` root | exit 0, the body on stdout, empty stderr | the same bytes; the server reads the same request bytes as from curl but for User-Agent |
| unknown issuer | the same leaf, `--cacert` names an unrelated root | exit 60, `unable to get local issuer certificate (20)` | exit 60, `NAME: (60) TLS certificate verification failed: issuer_mismatch` |
| wrong host | a leaf for `other.test` only, fetched as `localhost` | exit 60, `no alternative certificate subject name matches target hostname 'localhost'` | exit 60, `NAME: (60) TLS certificate verification failed: name_mismatch` |
| expired | a leaf for `localhost` whose notAfter has passed | exit 60, `certificate has expired (10)` | exit 60, `NAME: (60) TLS certificate verification failed: expired` |
| not yet valid | a leaf for `localhost` whose notBefore is ahead | exit 60, `certificate is not yet valid (9)` | exit 60, `NAME: (60) TLS certificate verification failed: not_yet_valid` |
| unusable bundle | `--cacert` names a file with no PEM certificate | exit 77, `error adding trust anchors from file: FILE` | exit 77, `NAME: (77) error adding trust anchors from file: FILE` |

In every refused row stdout is empty and the server reads no application byte:
the refusal comes before the request is written. curl follows its exit-60 line
with four lines pointing to its own documentation page; howl does not print
them. Each line ends with LF. `-s` without `-S` silences the line, as on
`http://`.

The other refusals of the TLS handshake keep curl's numeric classes: 60 for a
certificate-path failure the library names unambiguously (`issuer_mismatch`,
`name_mismatch`, `expired`, `not_yet_valid`, `not_ca`, `unknown_critical`,
`bad_usage`, `name_constraints`), 35 for every other handshake failure, as
`NAME: (35) TLS handshake failed: REASON`. `bad_signature`, `unsupported_alg`,
`weak_key` and `der` come from both the certificate path and CertificateVerify
in the bundled library, so howl cannot tell which; it reports them as 35. No
row promises those four, and curl reports a certificate-path signature failure
as 60. After the handshake, a failed TLS read is `NAME: (56) TLS receive
failed: REASON` and a failed write `NAME: (55) TLS send failed: REASON`.

## The scheme is part of a connection's and an origin's identity

Measured on the reference: a server port that answers both cleartext HTTP and
TLS gets a new TLS connection for an `https://` URL even when a cleartext
connection to the same host and port is open, and the reverse. Custom
`Authorization`, `Cookie` and `Host` fields stay with the first URL's scheme,
host and port: a redirect that changes only the scheme drops them, in either
direction, as one that changes the host or the port does.

- A kept connection carries a later request only when the scheme, host and
  port match. For HTTPS the trust settings must match as well.
- `-L` does not follow a redirect from HTTPS to HTTP. It exits 1 with
  `NAME: (1) HTTPS-to-HTTP redirect refused` (subject to `-s`/`-S`), with no
  connection to the HTTP target and no opt-in. `%{url_effective}` stays at the
  last URL fetched, `%{redirect_url}` names the refused target, and
  `%{num_redirects}` counts only followed redirects in this case.

| Row | Fixture | Expected |
|---|---|---|
| http then https on one port | two explicitly listed URLs, `http://localhost:P/one` then `https://localhost:P/two` | both clients: two connections, the second TLS; both bodies; `%{num_connects}` 1 each |
| https then http on one port | the same, in the other order | both clients: two connections, the first TLS; these are separate user-supplied URLs, not a redirect |
| private fields on a downgrade | HTTPS replies 302 to HTTP with explicit Authorization and Cookie on the first request | howl: no cleartext connection; curl: sends the cleartext request without those fields |
| downgrade refused | HTTPS replies 302 to an HTTP listener | howl: exit 1 with the first connection and no followed hop; curl: exit 0, one followed redirect and two connections |
| automatic referer | the same with `-e ';auto'` | howl: no cleartext connection; curl: sends the first URL as Referer |

## Redirects into https

`-L` follows a redirect into `https://` from `http://` or from another
`https://` URL, as the reference does. A new connection certifies the hop's
own URL host and uses the trust sources below. A same-origin hop can use an
eligible connection. Its refusals are those of a first URL, with the redirect
counted and the hop's URL as
`%{url_effective}`. `--max-redirs` and its exit 47, the method rules of
301/302/303/307/308, `-i` and `-e ';auto'` behave as on cleartext. The scheme
of the effective URL is `%{scheme}`'s answer; for a URL fetched without a
redirect, `%{url.scheme}` and `%{urle.scheme}` give it too.

| Row | Fixture | curl (pinned) | howl |
|---|---|---|---|
| http to https | `http://127.0.0.1:C/go` answers 302 to `https://localhost:A/fetch` | exit 0, the body; `%{num_redirects}` 1, `%{num_connects}` 2, `%{scheme}` `https` | the same |
| same origin | `https://localhost:A/go` answers 302 to `/fetch` | exit 0; both requests on one connection | the same |
| another port | `https://localhost:A/go` answers 302 to `https://localhost:B/fetch` | exit 0; two connections | the same |
| wrong name at the second hop | the target serves a leaf for `other.test` only | exit 60 after one redirect, its name-mismatch line; the target reads no request | exit 60, `NAME: (60) TLS certificate verification failed: name_mismatch`; the target reads no request |
| redirect limit | `http://` to `https://` to `https://`, `--max-redirs 1` | exit 47, `Maximum (1) redirects followed`; the third server is never contacted | the same |
| a loop | `https://localhost:A/loop` answers 302 to itself, `--max-redirs 2` | exit 47 after three requests on one connection | the same |
| private fields to https | one port speaking both, `http://localhost:P/go` answers 302 to `https://localhost:P/fetch`, with `-H Authorization` and `-H Cookie` | the TLS request carries neither | the same |
| POST kept by 307 | `-d x=1`, `http://` answers 307 to `https://` | the POST and its body over TLS | the same |
| both header blocks | `-i`, `http://` to `https://` | the 302's header block, the 200's, then the body | the same |
| scheme spellings in a Location | `HTTPS://localhost:A/fetch`; `//localhost:B/fetch` from an `https://` URL | both followed over TLS; `%{url_effective}` in lower case | the same |
| not followed | no `-L`, `http://` answers 302 to `https://` | exit 0, the 302's body; `%{redirect_url}` is the `https://` URL | the same |
| scheme write-out | `-w '%{scheme} %{url.scheme} %{urle.scheme}'` on `https://localhost:A/fetch` | `https https https` | the same |
| IP-address target | `https://localhost:A/go` answers 302 to `https://127.0.0.1:I/fetch`, whose leaf names that address | exit 0, the body | exit 2, `NAME: not yet implemented: an IP address as an https host`; the target sees no connection |
| target without `--cacert` | `http://` to `https://` with no `--cacert` and no trust variable | exit 60 from the system's bundle | the same: `NAME: (60) TLS certificate verification failed: issuer_mismatch` |

## Reusing HTTPS connections

With two same-origin URLs and a reusable reply, `%{num_connects}` reports
`1` then `0`. The open TLS connection is carried forward, not resumed with a
new handshake. Reuse requires the same direct route and verification host,
TLS minimum and verification mode, and the same CA source, pathname and file
contents. Each dial uses the same file snapshot that was checked against the
pool. Replacing the file at the same pathname prevents reuse; the pinned curl
reused its connection in that case.

An HTTP/1.1 reply may leave a connection open unless it says `Connection:
close`. HTTP/1.0 also needs `Connection: keep-alive`. The reply must be read
through its complete Content-Length or final chunk and trailers, or carry no
body by definition (HEAD, 204, or 304). For HTTPS, ambiguous framing, a
chunk-size suffix, or a trailer the client cannot validate may still be read
for that transfer but prevent reuse. A close-delimited reply, a failed or
aborted response (including `--fail`), and a followed redirect with an
undrained body also leave no reusable connection. If the last decrypted
record still holds bytes after the response ends, the connection is dropped.

Before sending the next request, a readable socket or a failed readiness
check causes howl to open a fresh connection. Readability can mean EOF or a
pending TLS record, which the current TLS client cannot classify without
continuing to read. This can drop a connection curl could have kept, for
example if a late session ticket is waiting. The check cannot know about
bytes that have not arrived yet.

If reading the selected connection reaches end of stream, howl can resend
once per URL on a fresh connection, only for a bodyless GET or HEAD and only
if it has received no HTTP reply bytes, including a partial status line.
Write errors, other I/O failures and timeouts do not qualify. A replay uses the
same attempt deadline. Unlike the pinned curl, howl does not automatically
replay POST or a request whose reply had already started. Each top-level URL starts
its own `--max-time` budget, not the preceding socket's.

## Where trust comes from

The first of these that applies names the one file howl reads for its trust
anchors, for a first URL and every `https://` redirect target alike. A
variable that is unset or empty is skipped.

1. `--cacert FILE`.
2. `CURL_CA_BUNDLE`.
3. `SSL_CERT_FILE`.
4. The system's bundle: the first regular file among, on macOS,
   `/etc/ssl/cert.pem`; elsewhere (Linux and PAX),
   `/etc/ssl/certs/ca-certificates.crt` (Debian, Ubuntu, Arch, Alpine with
   ca-certificates), `/etc/pki/tls/certs/ca-bundle.crt` (Fedora, RHEL),
   `/etc/ssl/ca-bundle.pem` (openSUSE),
   `/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem` (RHEL's extracted set),
   `/etc/ssl/cert.pem`, and last PAX's `/etc/ssl/certs/ca-roots.der`. That last
   file is Mozilla's set as curl extracts it, its certificates' DER
   concatenated, and is read as DER; every other file is read as PEM.

The reference reads the variables in the same order (measured, with
`--cacert` before both and `CURL_CA_BUNDLE` before `SSL_CERT_FILE`). Its
system bundle is the one path its build was configured with. howl looks
through the list because one static howl runs on every Linux distribution,
each of which keeps its bundle in its own place. On the CI image both read
Ubuntu's bundle. On macOS the file is the one the system's curl reads, not
the keychain: certificates added to the keychain are not trusted.

- A file named by a variable that is missing, unreadable or holds no usable
  certificate is refused as an unusable `--cacert` file is: exit 77,
  `NAME: (77) error adding trust anchors from file: FILE`.
- No file at all (no `--cacert`, no variable, none of the list present):
  exit 77, `NAME: (77) no CA certificate bundle found; name one with --cacert`.
- `SSL_CERT_DIR`, set and not empty, with no `--cacert`: refused by name, exit
  2, before any connection (below). The reference reads it as a directory of
  certificates named by subject hash; howl reads no such directory yet, and
  would otherwise trust less than the reference does without saying so.
- Anchors the bundled library cannot parse are skipped, so a server whose chain
  reaches only such a root is refused `issuer_mismatch` where the reference may
  fetch.

| Row | Fixture | curl (pinned) | howl |
|---|---|---|---|
| system bundle | no `--cacert`, no variable; the test root is in no system bundle | exit 60, `unable to get local issuer certificate (20)` | exit 60, `NAME: (60) TLS certificate verification failed: issuer_mismatch` |
| `CURL_CA_BUNDLE` | names the test root's file | exit 0, the body | the same |
| `SSL_CERT_FILE` | names the test root's file | exit 0, the body | the same |
| the variables' order | `CURL_CA_BUNDLE` names an unrelated root, `SSL_CERT_FILE` the test root | exit 60 | exit 60, `issuer_mismatch` |
| `--cacert` first | `--cacert` names the test root, `CURL_CA_BUNDLE` an unrelated one | exit 0 | the same |
| an empty variable | `CURL_CA_BUNDLE` empty, `SSL_CERT_FILE` the test root | exit 0 | the same |
| a missing file | `CURL_CA_BUNDLE` names no file | exit 77 | exit 77, `error adding trust anchors from file: FILE`, before any connection |
| an unusable file | `CURL_CA_BUNDLE` names a file with no certificate | exit 77 | the same line as above, before any connection |
| a hashed directory | `SSL_CERT_DIR` set, no `--cacert` | exit 60 (the directory holds no root it uses) | exit 2, `NAME: not yet implemented: SSL_CERT_DIR`, before any connection |

## TLS 1.2

The bundled library speaks TLS 1.3 only. A server that speaks only TLS 1.2
answers its hello with a `protocol_version` alert, which the library reports
as `handshake_failure`, as it does every alert but one. howl therefore exits
35 with `NAME: (35) TLS handshake failed: handshake_failure`; the reference
negotiates TLS 1.2 and fetches. A named refusal needs the library to report
the alert's description.

| Row | Fixture | curl (pinned) | howl |
|---|---|---|---|
| TLS 1.2 only | a server limited to TLS 1.2, `--cacert` the test root | exit 0, the body | exit 35, `NAME: (35) TLS handshake failed: handshake_failure`; no request is sent |

## Refused by name, before any connection (exit 2)

- `SSL_CERT_DIR` set and not empty with no `--cacert`: `NAME: not yet
  implemented: SSL_CERT_DIR`. A redirect target into `https://` is refused the
  same way, before any connection to it.
- An IP-address host in an `https://` URL: `NAME: not yet implemented: an IP
  address as an https host`. The bundled library checks DNS names only. A
  redirect target is refused the same way, before any connection to it.
- `--cacert` naming a file that does not exist: curl's exit 2 and its three
  lines, `option --cacert: is badly used here` among them, with NAME.
- `-k`/`--insecure`, `--capath`, `--cert`, `--key`, `--ciphers`,
  `--tlsv1.x`, `--tls-max` and the other TLS options stay refused by name as
  options not yet in the table.

## Ending the response body

A response without a Content-Length or final chunk relies on its connection
ending to mark the body complete. Over HTTPS, howl requires an authenticated
TLS `close_notify` for that ending. A bare transport EOF fails with exit 56
and `NAME: (56) TLS response ended without close_notify`; stdout may already
contain bytes. The pinned curl is tested for this exit class beside howl; its
OpenSSL text is not copied. A complete Content-Length or chunk stream does
not depend on the connection ending. A short Content-Length still fails with
18 even when followed by an authenticated alert.

Supported builds use a digest-guarded source copy of the pinned standard
library. The small read-boundary adapter tells howl how the existing TLS
reader ended after record authentication. It does not replace or modify
the handshake, certificate verification, or record protection.

## Not matched yet (no row claims these)

- A redirect between two different DNS names over TLS: the rows can name only
  `localhost` for TLS without `--resolve`, which is not in the option table
  yet, so no row moves between two TLS names; the hop from `127.0.0.1` to
  `localhost` shows each hop certified by its own host.
- A certificate with more than one fault: the bundled library judges the
  leaf's validity window first, then its name, then builds the path, so a leaf
  for the wrong host from an unknown issuer is reported as `name_mismatch`,
  where curl reports the issuer first.
- `%{url.scheme}` and `%{urle.scheme}` after a redirect that changes the
  scheme: the manual describes the first as the URL fetched and the second as
  the effective one, and howl answers so, but a host curl printed the first
  URL's scheme for both; no row claims either until the reference is measured.
- `--connect-timeout` bounds the TCP dial only; `-m` bounds the handshake as
  part of the attempt.
- TLS 1.2 (see its row), other suites and groups, HelloRetryRequest, session
  resumption, and HTTP/2 over TLS.
- `--capath`, `SSL_CERT_DIR` and the reference's configured certificate
  directory: no directory of hashed certificates is read. On Ubuntu that
  directory holds the same roots as the bundle howl reads.
- The reference's exit-77 line for a file named by `CURL_CA_BUNDLE` or
  `SSL_CERT_FILE`: the rows check its exit only until the pinned curl's
  phrase for that case is recorded.

## Cost

A handshake is several X25519 and signature operations in wolf code, so it is
measured in seconds at unoptimized tiers. `tools/https-test --measure` times a
local fetch and reads its peak memory beside a curl on the same host; the
numbers belong to the take that printed them, not to this file.

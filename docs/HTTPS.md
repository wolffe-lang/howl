# HTTPS, first slice: the contract

This file is written before the code it describes. `tools/https-test` holds
its rows. Every row runs against a local TLS server on 127.0.0.1 with a test
PKI made fresh for each take; no row reaches the public internet.

## What howl offers

- `https://HOST[:PORT]/…` with HOST a DNS name; the default port is 443. The
  Host field follows the cleartext rules (the port appears only when it is not
  443).
- TLS 1.3 only, one cipher suite (TLS_CHACHA20_POLY1305_SHA256), one key
  exchange group (X25519), and the six CertificateVerify schemes the bundled
  standard library verifies: ed25519, ecdsa_secp256r1_sha256,
  ecdsa_secp384r1_sha384 and rsa_pss_rsae_sha256/384/512. No ALPN is offered;
  the reply is read as HTTP/1.1. SNI carries the URL's host in lower case.
- Trust comes from `--cacert FILE` only: a PEM file of one or more
  `CERTIFICATE` blocks, each one a trust anchor. The last `--cacert` wins.
- The server's chain must reach one of those anchors, every certificate must be
  inside its validity window at the current UTC time, and a subjectAltName
  dNSName of the leaf must match the URL's host (RFC 9525: case-insensitive, a
  wildcard only as the whole left-most label, no common-name fallback). The
  CertificateVerify signature and the server Finished must verify. Until all of
  these pass, no HTTP byte is sent.
- The request, the reply and every cleartext option that applies to them
  (`-o`, `-i`, `-I`, `-D`, `-H`, `-w`, `-f`, …) behave as on `http://`.

## What howl promises on the same fixture as the reference curl

Exit codes and stdout match the pinned curl 8.23.0 on the same server, PKI and
argv. The diagnostic text is howl's own one-line stage and reason, never a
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

## Refused by name, before any connection (exit 2)

- `https://` without `--cacert`: `NAME: not yet implemented: https without
  --cacert`. curl would read its default bundle or `CURL_CA_BUNDLE` /
  `SSL_CERT_FILE`; howl reads no default store yet.
- An IP-address host in an `https://` URL: `NAME: not yet implemented: an IP
  address as an https host`. The bundled library checks DNS names only.
- `--cacert` naming a file that does not exist: curl's exit 2 and its three
  lines, `option --cacert: is badly used here` among them, with NAME.
- `-k`/`--insecure`, `--capath`, `--cert`, `--key`, `--ciphers`,
  `--tlsv1.x`, `--tls-max` and the other TLS options stay refused by name as
  options not yet in the table.
- A redirect into `https://` stays refused as before.

## Not matched yet (no row claims these)

- A kept HTTPS connection: each HTTPS transfer closes its connection after the
  reply, so `%{num_connects}` counts one per HTTPS URL where curl may reuse.
- A close-delimited body over TLS ends at the server's close_notify or at a
  bare end of stream alike; the bundled library does not tell them apart, so
  curl's exit 56 for a stream cut without close_notify is not matched.
- A certificate with more than one fault: the bundled library checks the
  leaf's name before it builds the path, so a leaf that is both for the wrong
  host and expired (or from an unknown issuer) is reported as `name_mismatch`,
  where curl reports the path fault first.
- `%{scheme}` and its spellings still print `http` for an https URL.
- `--connect-timeout` bounds the TCP dial only; `-m` bounds the handshake as
  part of the attempt.
- TLS 1.2, other suites and groups, HelloRetryRequest, session resumption, and
  HTTP/2 over TLS.

## Cost

A handshake is several X25519 and signature operations in wolf code, so it is
measured in seconds at unoptimized tiers. `tools/https-test --measure` times a
local fetch and reads its peak memory beside a curl on the same host; the
numbers belong to the take that printed them, not to this file.

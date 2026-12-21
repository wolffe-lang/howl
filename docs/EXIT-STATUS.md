# Exit status

Howl uses these statuses for its supported HTTP/1.1 and HTTPS subset. With
several transfers the last transfer decides the status, unless `--fail-early`
stops at the first failure or the command refuses an option before any
transfer. `-s` suppresses transfer diagnostics; `-sS` restores them. A nonzero
status does not imply that the command wrote nothing.

| Status | Meaning in howl | Comparison or witness |
|---:|---|---|
| 0 | Success, help or version. An HTTP error response is not itself a failed transfer without `-f`. | `first_light` captures and `tools/release-cli-test` |
| 1 | Unsupported protocol or HTTP version, or a malformed status code. An HTTPS-to-HTTP redirect is also refused with 1. | `tools/parser-test`; `tools/https-test` checks the intentional redirect difference |
| 2 | Bad, missing or refused option; recognized HTTPS input outside the supported subset. | `tools/release-cli-test`, `tools/policy-test`, `tools/https-test`; unsupported curl features need not fail in curl |
| 3 | Rejected URL or malformed glob. | `glob` and `redirect` captures |
| 7 | Could not connect. | `tools/connect-test`; does not promise curl's separate exit 6 for DNS failure |
| 8 | Malformed response such as an invalid Content-Length, or multiple Location fields on a followed redirect. | `first_light` and `redirect` captures |
| 18 | Response ended before its declared body or chunk stream finished. | `first_light` captures |
| 22 | HTTP status 400 or higher with `-f`. | `first_light` captures |
| 23 | Could not create, open or write output. | `output_dir`, `remote_name` captures and `tools/policy-test` |
| 26 | Could not open or read local input. | `upload` captures and `tools/policy-test` |
| 28 | Connect or transfer deadline expired. | `timeout` captures and `tools/connect-test` |
| 33 | The response cannot satisfy the requested resume offset. | `resume` captures and `tools/policy-test` |
| 35 | TLS handshake failed outside the explicitly recognized certificate-path failures. | TLS 1.2 refusal and policy rows; see [HTTPS](HTTPS.md) for limits on curl parity |
| 47 | Maximum followed redirects reached. | `redirect` captures and `tools/https-test` |
| 52 | Empty reply from the peer. | `first_light` captures and `tools/policy-test` |
| 55 | TLS send failure reported by the TLS diagnostic renderer. | TLS policy rows; not a promise that every socket write error is distinguishable |
| 56 | Receive failure, including malformed chunk framing or a TLS read failure. | `first_light` captures and TLS policy rows |
| 60 | TLS certificate verification failed. | `tools/https-test`: unknown issuer, wrong host, expired and not yet valid |
| 65 | A redirect or retry would need to send stdin a second time. | `upload` captures and `tools/policy-test` |
| 77 | No usable CA certificate bundle. | `tools/https-test` |

See [Deliberate differences](DIVERGENCES.md) for exact diagnostic differences
and [HTTPS](HTTPS.md) for verification and transport limits.

## Output files

Ordinary `-o` and `-O` writes can truncate an existing file once response
processing opens it; `-D` can truncate its header file before the first
request. `-OJ` refuses an existing name supplied by Content-Disposition, but
can still overwrite a URL-derived fallback when there is no usable header
name. None is an atomic download; a failed transfer can leave an empty or
partial file. Resuming with `-C` writes into a file by byte offset, not by
checking integrity. Use a new directory or name for a download, check status
and any expected digest, then move it into place. `--no-clobber` and
`--remove-on-error` are not implemented.

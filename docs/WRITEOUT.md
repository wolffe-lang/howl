# Write-out surface

The first light implemented fourteen scalars and seven literal/control forms;
`-L` adds `url_effective`, `redirect_url` and `num_redirects`, `-e` adds
`referer`, `--retry` adds `num_retries`, and several URLs add `urlnum` and
`content_type`. Every remaining
entry in the M1 contract belongs to the options follow-up and is refused by name with exit 2 before a connection. It is not replaced by an
empty string, zero, or invented metadata. Unknown variables use the same explicit
not-yet refusal until the complete option/format grammar arrives.

The row prefixes below are in `tools/writeout-test`. Implemented entries are
compared against curl for length, chunked with/without trailers, close-delimited,
informational, HEAD, failed HTTP, empty reply and truncated-body responses.
The committed captures in `tests/captures/` are the macOS replay inputs. Deferred entries have
own-behavior refusal rows, not supposed curl-agreement rows.

| Variable or form | State | Row prefix |
| --- | --- | --- |
| `http_code` | Implemented | `writeout-http_code-*` |
| `response_code` | Implemented | `writeout-response_code-*` |
| `http_version` | Implemented | `writeout-http_version-*` |
| `method` | Implemented | `writeout-method-*` |
| `content_type` | Implemented | `writeout-content_type-*` |
| `filename_effective` | Implemented | `writeout-filename_effective-*` |
| `url_effective` | Implemented | `writeout-url_effective-*` |
| `url` | Implemented | `writeout-url-*` |
| `redirect_url` | Implemented | `writeout-redirect_url-*` |
| `referer` | Implemented | `writeout-referer-*` |
| `scheme` | Implemented | `writeout-scheme-*` |
| `num_connects` | Implemented | `writeout-num_connects-*` |
| `num_headers` | Implemented | `writeout-num_headers-*` |
| `num_redirects` | Implemented | `writeout-num_redirects-*` |
| `num_retries` | Implemented | `writeout-num_retries-*` |
| `conn_id` | Not-yet: options follow-up | `writeout-not-yet-conn_id` |
| `urlnum` | Implemented | `writeout-urlnum-*` |
| `xfer_id` | Not-yet: options follow-up | `writeout-not-yet-xfer_id` |
| `size_download` | Implemented | `writeout-size_download-*` |
| `size_upload` | Implemented (no upload support) | `writeout-size_upload-*` |
| `size_delivered` | Not-yet: options follow-up | `writeout-not-yet-size_delivered` |
| `size_header` | Implemented | `writeout-size_header-*` |
| `exitcode` | Not-yet: options follow-up | `writeout-not-yet-exitcode` |
| `errormsg` | Not-yet: options follow-up | `writeout-not-yet-errormsg` |
| `header_json` | Not-yet: options follow-up | `writeout-not-yet-header_json` |
| `url.scheme` | Implemented | `writeout-url-scheme-*` |
| `url.host` | Not-yet: options follow-up | `writeout-not-yet-url-host` |
| `url.port` | Not-yet: options follow-up | `writeout-not-yet-url-port` |
| `url.path` | Not-yet: options follow-up | `writeout-not-yet-url-path` |
| `url.query` | Not-yet: options follow-up | `writeout-not-yet-url-query` |
| `url.fragment` | Not-yet: options follow-up | `writeout-not-yet-url-fragment` |
| `url.zoneid` | Not-yet: options follow-up | `writeout-not-yet-url-zoneid` |
| `urle.scheme` | Implemented | `writeout-urle-scheme-*` |
| `urle.host` | Not-yet: options follow-up | `writeout-not-yet-urle-host` |
| `urle.port` | Not-yet: options follow-up | `writeout-not-yet-urle-port` |
| `urle.path` | Not-yet: options follow-up | `writeout-not-yet-urle-path` |
| `urle.query` | Not-yet: options follow-up | `writeout-not-yet-urle-query` |
| `urle.fragment` | Not-yet: options follow-up | `writeout-not-yet-urle-fragment` |
| `urle.zoneid` | Not-yet: options follow-up | `writeout-not-yet-urle-zoneid` |
| `%{stderr}` | Implemented | `writeout-stderr-*` |
| `%{stdout}` | Implemented | `writeout-stdout-*` |
| `%%` | Implemented | `writeout-percent-*` |
| `\n` | Implemented | `writeout-newline-*` |
| `\r` | Implemented | `writeout-carriage-return-*` |
| `\t` | Implemented | `writeout-tab-*` |
| Literal text, including UTF-8 | Implemented | `writeout-literal-*` |
| `%{onerror}` | Not-yet: options follow-up | `writeout-not-yet-onerror` |
| `%header{name}` | Not-yet: options follow-up | `writeout-not-yet-header` |
| `%header{name:all:separator}` | Not-yet: options follow-up | `writeout-not-yet-header-all` |
| `%output{filename}` | Not-yet: options follow-up | `writeout-not-yet-output` |
| `%output{>>filename}` | Not-yet: options follow-up | `writeout-not-yet-output-append` |
| `@formatfile` | Not-yet: options follow-up | `writeout-not-yet-format-file` |
| `@-` | Not-yet: options follow-up | `writeout-not-yet-format-stdin` |

Timing/rate/endpoint fields, TLS backend fields and all-values `json` are outside
this deterministic first-light set; no blanket normalization is introduced.
Progress presentation and `-v` are also not-yet, assigned to the options follow-up.
`--no-progress-meter` is accepted and changes nothing, since howl draws no meter.
They are not represented by fabricated progress counters or trace events.

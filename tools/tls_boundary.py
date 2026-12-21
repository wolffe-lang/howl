"""A guarded adapter for the pinned Wolf standard library's TLS read boundary.

Do not fork record processing. Expose close_notify only after the existing
record opener has authenticated the alert; preserve the ordinary transport
EOF and reject malformed or other alerts. No change to keys or verification.
"""
import hashlib
import shutil

CLIENT = 'x/tls/client/client.lu'
PIN = '0dde018f171f3de9117be96faa8d2a658bbf8a4a7348ce60cc77ce4687b70aaf'


def apply(source, dest):
    original = (source / CLIENT).read_bytes()
    if hashlib.sha256(original).hexdigest() != PIN:
        raise SystemExit('TLS close adapter needs review for this standard-library source')
    text = original.decode()
    start = text.index('/// One record\'s application data, deprotected.')
    end = text.index('/// Seal `data` as one application-data record', start)
    read = text[start:end]
    # This insertion is downstream of record.open() and its failure handling.
    # It never classifies an outer record type or a transport byte as an alert.
    before = '''            if ctype == record.content_type_alert() {
                return closed
            }'''
    after = '''            if ctype == record.content_type_alert() {
                let alert = record.content_of(inner)
                if alert.len != 2 { return decode_error }
                if alert[1] == 0 as byte { return close_notify }
                return unexpected_message
            }'''
    if read.count(before) != 1 or read.count('    closed,\n') != 1:
        raise SystemExit('unexpected TLS read boundary')
    read = read.replace(before, after).replace('    closed,\n', '    closed,\n    close_notify,\n')
    read = read[read.index('pub fn read(mut'):].replace('pub fn read(mut', 'pub fn read_with_close(mut', 1)
    read = ('''/// Read protected application data, distinguishing transport EOF (`closed`)
/// from a verified close_notify alert (`close_notify`). Other alerts fail.
''' + read)
    wrapper = '''/// Read protected application data; `closed` also includes close_notify.
pub fn read(mut c: Client) -> List[byte] ! {
    closed,
    timeout,
    bad_record_mac,
    decode_error,
    unexpected_message,
    io,
} {
    read_with_close(mut c) else |e| match e {
        closed => { return closed },
        close_notify => { return closed },
        timeout => { return timeout },
        bad_record_mac => { return bad_record_mac },
        decode_error => { return decode_error },
        unexpected_message => { return unexpected_message },
        io => { return io },
    }
}

'''
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(source, dest)
    (dest / CLIENT).write_text(text[:start] + read + wrapper + text[end:])

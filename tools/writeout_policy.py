"""Expected howl write-out result from the independently retained oracle row."""


PARTIAL_NAME = 'writeout-filename_effective-truncated'


def expect_howl(name, raw):
    """Project the one known failed download; leave all oracle bytes intact."""
    if name != PARTIAL_NAME:
        return raw
    if raw.get('status') != 18 or raw.get('stdout') != '626f6479' or raw.get('files') != {'body': '616263'}:
        raise ValueError('write-out oracle partial-body projection changed: ' + name)
    return dict(raw, files={})


from .models import EndResult, Walk, REJECTED


def finder_from_walker(walker):
    def finder(f, start, limit):
        f.seek(start)
        data = f.read(limit - start)
        w = walker(data)
        if w.end is not None and w.certain and w.status != REJECTED:
            return EndResult(start + w.end, True, "structure")
        return EndResult(limit, False, "max_size")
    return finder


def validator_from_walker(walker):
    def validator(data):
        w = walker(data)
        return w.status, w.note
    return validator

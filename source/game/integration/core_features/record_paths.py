"""JSON-pointer paths and copied field differences for reviewed records."""
from copy import deepcopy

def path(*parts):
    return '/'+ '/'.join(str(p).replace('~','~0').replace('/','~1') for p in parts)


def difference(before,after,prefix):
    return [dict(path=path(*prefix,k),before=deepcopy(before.get(k)),after=deepcopy(after.get(k)))
            for k in sorted(set(before)|set(after)) if before.get(k)!=after.get(k)]


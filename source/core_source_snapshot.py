"""Reject an editable-source cache that does not describe one current snapshot."""
import hashlib
import io
import tokenize
import os
from pathlib import Path
import zipfile

_verified=None


def python_text(raw):
    encoding,_=tokenize.detect_encoding(io.BytesIO(raw).readline)
    return raw.decode(encoding).replace('\r\n','\n').replace('\r','\n')


def source_state(folder):
    result={}
    for path in sorted(folder.rglob('*.py')):
        stat=path.stat();result[path.relative_to(folder).as_posix()]=(stat.st_mtime_ns,stat.st_size)
    return result


def validate(root=None):
    global _verified
    explicit=root is not None
    if not explicit:
        root=os.environ.get('WILDER_WORLDS_CONTRIBUTOR_ROOT')
        if not root:return None
        if _verified is not None:return _verified
    root=Path(root);source=root/'source';archive=root/'game/source-cache.zip'
    try:
        before=source_state(source)
        if not before:raise ValueError('Editable Python source is missing.')
        archive_before=archive.stat()
        hashes={}
        with zipfile.ZipFile(archive) as cache:
            names={name for name in cache.namelist() if name.endswith('.py')}
            if names!=set(before):raise ValueError('Cached and editable module lists differ.')
            for name in before:
                live=python_text((source/name).read_bytes());cached=python_text(cache.read(name))
                if live!=cached:raise ValueError('Cached code differs from editable source: '+name)
                hashes[name]=hashlib.sha256(live.encode('utf-8')).hexdigest()
        if source_state(source)!=before:raise ValueError('Editable source changed during verification.')
        archive_after=archive.stat()
        if (archive_before.st_mtime_ns,archive_before.st_size)!=(archive_after.st_mtime_ns,archive_after.st_size):
            raise ValueError('The source cache changed during verification.')
    except (OSError,ValueError,zipfile.BadZipFile,EOFError,KeyError,RuntimeError,UnicodeError,SyntaxError) as exc:
        raise RuntimeError('The editable source snapshot could not be verified. Rebuild Source and restart. '+str(exc)) from exc
    receipt=dict(modules=len(hashes),sha256=hashlib.sha256(repr(sorted(hashes.items())).encode('utf-8')).hexdigest())
    if not explicit:_verified=receipt
    return receipt

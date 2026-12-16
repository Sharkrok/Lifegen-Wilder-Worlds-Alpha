import os, runpy, sys, json, zipfile, importlib
from pathlib import Path

try:
    executable_dir = Path(sys.executable).resolve().parent
    installed_root = executable_dir / '_internal' / 'wilder-worlds'
    installed_layout = installed_root.exists()
    root = installed_root if installed_layout else executable_dir.parent
    source = root / 'source'
    if source.is_symlink() or source.is_junction() or not (source / 'main.py').is_file():
        raise RuntimeError('The editable source folder is missing. Restore it beside the game folder.')
    cache = root / 'game' / 'source-cache.zip'
    state_path = root / 'game' / 'source-cache.json'
    files = []
    for current, dirs, names in os.walk(source):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__' and not (Path(current)/d).is_symlink() and not (Path(current)/d).is_junction())
        for name in sorted(names):
            if name.endswith('.py'):
                path = Path(current)/name
                if path.is_symlink() or path.is_junction():
                    raise ValueError('Linked source file refused')
                stat = path.stat()
                files.append((path, path.relative_to(source).as_posix(), stat.st_mtime_ns, stat.st_size))
    state = {name:[stamp,size] for _,name,stamp,size in files}
    try:
        unchanged = json.loads(state_path.read_text(encoding='utf-8')) == state
    except (OSError, ValueError):
        unchanged = False
    if installed_layout and '--rebuild-source' not in sys.argv:
        os.environ['WILDER_WORLDS_CONTRIBUTOR_ROOT'] = str(root)
        sys.path.insert(0, str(cache))
        try:
            import core_source_snapshot
            core_source_snapshot.validate()
            unchanged = True
        except (OSError, ValueError, RuntimeError, ImportError, zipfile.BadZipFile, KeyError):
            sys.modules.pop('core_source_snapshot', None)
            unchanged = False
        finally:
            sys.path.pop(0)
    if not unchanged or not cache.is_file() or '--rebuild-source' in sys.argv:
        temporary = cache.with_suffix('.zip.pending')
        with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
            directories = set()
            for _,name,_,_ in files:
                parent = Path(name).parent
                while str(parent) != '.':
                    directories.add(parent.as_posix()+'/')
                    parent = parent.parent
            for directory in sorted(directories):
                archive.writestr(directory,b'')
            for path,name,_,_ in files:
                data = path.read_bytes()
                compile(data,name,'exec',dont_inherit=True)
                archive.writestr(name,data)
        os.replace(temporary,cache)
        state_path.write_text(json.dumps(state,sort_keys=True),encoding='utf-8')
        importlib.invalidate_caches()
    if '--rebuild-source' in sys.argv:
        raise SystemExit(0)
    sys.path.insert(0, str(cache))
    os.environ['WILDER_WORLDS_CONTRIBUTOR_ROOT'] = str(root)
    os.environ['WILDER_WORLDS_CONTRIBUTOR'] = '1'
    os.environ['WILDER_WORLDS_INSTALLED_LAYOUT'] = '1' if installed_layout else '0'
    os.environ['WILDER_WORLDS_RESOURCE_DIR'] = str(Path(sys.executable).resolve().parent / '_internal')
    data_override = os.environ.get('WILDER_WORLDS_DATA_DIR')
    default_data = root / 'contributor-data'
    if installed_layout and not data_override:
        local = os.environ.get('LOCALAPPDATA')
        if not local or not Path(local).is_absolute():
            raise ValueError('A valid local application-data folder is required')
        default_data = Path(local) / 'Wilder Worlds'
    data = Path(data_override or default_data)
    if not data.is_absolute():
        raise ValueError('WILDER_WORLDS_DATA_DIR must be an absolute path')
    os.environ['WILDER_WORLDS_DATA_DIR'] = str(data)
    os.chdir(os.environ['WILDER_WORLDS_RESOURCE_DIR'])
    if '--check' in sys.argv:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
        try:
            runpy.run_module('check_build', run_name='__main__')
        except Exception:
            import traceback
            traceback.print_exc()
            raise SystemExit(1)
    else:
        runpy.run_module('main', run_name='__main__')

except Exception:


    if '--check' in sys.argv or '--rebuild-source' in sys.argv:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
    raise

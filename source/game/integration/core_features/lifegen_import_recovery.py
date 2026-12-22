"""Reconcile owned interrupted imports without deleting unknown destination data."""
import os
from . import lifegen_import as transfer


def process_live(pid):
    """Unknown or inaccessible process state is treated as possibly active."""
    if type(pid) is not int or pid<=0:return None
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];kernel.WaitForSingleObject.restype=wintypes.DWORD
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.OpenProcess(0x100000|0x1000,False,pid)
        if not handle:return False if ctypes.get_last_error()==87 else None
        try:
            result=kernel.WaitForSingleObject(handle,0)
            return True if result==258 else False if result==0 else None
        finally:kernel.CloseHandle(handle)
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return None


def reconcile(destination,area):
    destination=transfer.direct(destination);area=transfer.direct(area)
    if area.parent!=destination or not area.name.startswith('.import-'):raise ValueError('Invalid import recovery scope.')
    path=area/'transaction.json';record=transfer.decode(path.read_bytes())
    save_id=transfer.name(record.get('destination_id'));source_id=transfer.name(record.get('source_id'))
    lock=destination/('.import-lock-'+save_id)
    if lock.exists():
        transfer.direct(lock)
        try:owner=transfer.decode(lock.read_bytes())
        except (ValueError,OSError):return dict(status='possibly_active',changed=False)
        if owner.get('destination_id')!=save_id or process_live(owner.get('pid')) is not False:
            return dict(status='possibly_active',changed=False)
    state=record.get('status')
    if state not in ('committing','committed'):return dict(status='isolated',transaction_status=state,changed=False)
    if transfer.files(area/'original',source_id)!=record.get('inventory'):
        return dict(status='conflict',reason='Retained original differs from the transaction.',changed=False)
    if state=='committed':
        # Registration is finished. Ordinary play, editing and intentional save
        # deletion may change its destination; this is a historical receipt,
        # not an integrity comparison against the first converted save.
        lock.unlink(missing_ok=True)
        return dict(status='committed',save_id=save_id,changed=False)
    expected=record.get('native_report',{}).get('destination_inventory')
    if not isinstance(expected,list):return dict(status='needs_review',reason='No verified converted inventory.',changed=False)
    folder=transfer.direct(destination/save_id);header=transfer.direct(destination/(save_id+'clan.json'))
    if folder.exists() and header.exists():
        if transfer.files(destination,save_id)!=expected:return dict(status='conflict',reason='Destination differs from the verified converted copy.',changed=False)
        if state=='committing':
            record['status']='committed';record['recovered_after_registration']=True;transfer.write_json(path,record)
        lock.unlink(missing_ok=True)
        return dict(status='committed',save_id=save_id,changed=state=='committing')
    if header.exists():return dict(status='conflict',reason='A destination header exists without its verified folder.',changed=False)
    working=transfer.direct(area/'working');pending=transfer.direct(working/save_id)
    if folder.exists():
        expected_folder=[row for row in expected if row['path']!=save_id+'clan.json']
        if pending.exists() or transfer.files(destination,save_id,require_header=False)!=expected_folder:
            return dict(status='conflict',reason='Unregistered destination data changed; it was retained.',changed=False)
        os.rename(folder,pending)
    elif not pending.is_dir():return dict(status='needs_review',reason='The staged converted folder is unavailable.',changed=False)
    # The source is revalidated by the caller and the native adapter runs again
    # before any retry. Recovery itself never registers an unregistered copy.
    record['status']='awaiting_native_validation';record['recovered_before_registration']=True
    transfer.write_json(path,record);lock.unlink(missing_ok=True)
    return dict(status='isolated',transaction_status=record['status'],changed=True)

"""Application-specific XGPro 13.16 controller. No chip write/erase operation.

Default command is inspect. Live actions are constrained to an explicit allowlist.
Uses documented Win32 control messages, never a screen-coordinate click.
"""
from __future__ import annotations

import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from pathlib import Path
import sys
import time
from datetime import datetime, timezone
import uuid
import msvcrt
from contextlib import contextmanager

EXPECTED_EXE = Path(r'D:\Xgpro\Xgpro.exe')
EXPECTED_TITLE = 'Xgpro v13.16'
EXPECTED_SHA256 = '4eb0a063151ffcaee1f7acd19b1548cadfafcad22162ed311dc78d2d799c35ba'
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / '03_Analyzy' / 'RE_2026-10-23' / 'xgpro_live'

if sys.platform != 'win32':
    raise RuntimeError('This tool requires Windows')

U = C.WinDLL('user32', use_last_error=True)
K = C.WinDLL('kernel32', use_last_error=True)
LRESULT = C.c_ssize_t
UPTR = C.c_size_t
WNDENUM = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

def bind(lib, name, result, args):
    fn = getattr(lib, name)
    fn.restype = result
    fn.argtypes = args
    return fn

bind(U, 'EnumWindows', W.BOOL, [WNDENUM,W.LPARAM])
bind(U, 'EnumChildWindows', W.BOOL, [W.HWND,WNDENUM,W.LPARAM])
bind(U, 'GetWindowThreadProcessId', W.DWORD, [W.HWND,C.POINTER(W.DWORD)])
bind(U, 'GetWindowTextLengthW', C.c_int, [W.HWND])
bind(U, 'GetWindowTextW', C.c_int, [W.HWND,W.LPWSTR,C.c_int])
bind(U, 'GetClassNameW', C.c_int, [W.HWND,W.LPWSTR,C.c_int])
bind(U, 'GetDlgCtrlID', C.c_int, [W.HWND])
bind(U, 'GetWindow', W.HWND, [W.HWND,W.UINT])
bind(U, 'IsWindow', W.BOOL, [W.HWND])
bind(U, 'IsWindowVisible', W.BOOL, [W.HWND])
bind(U, 'IsWindowEnabled', W.BOOL, [W.HWND])
bind(U, 'IsChild', W.BOOL, [W.HWND,W.HWND])
bind(U, 'GetForegroundWindow', W.HWND, [])
bind(U, 'GetMenu', W.HMENU, [W.HWND])
bind(U, 'GetMenuItemCount', C.c_int, [W.HMENU])
bind(U, 'GetMenuItemID', W.UINT, [W.HMENU,C.c_int])
bind(U, 'GetSubMenu', W.HMENU, [W.HMENU,C.c_int])
bind(U, 'GetMenuStringW', C.c_int, [W.HMENU,W.UINT,W.LPWSTR,C.c_int,W.UINT])
bind(U, 'PostMessageW', W.BOOL, [W.HWND,W.UINT,W.WPARAM,W.LPARAM])
bind(U, 'SendMessageTimeoutW', LRESULT,
     [W.HWND,W.UINT,W.WPARAM,W.LPARAM,W.UINT,W.UINT,C.POINTER(UPTR)])
bind(K, 'OpenProcess', W.HANDLE, [W.DWORD,W.BOOL,W.DWORD])
bind(K, 'QueryFullProcessImageNameW', W.BOOL,
     [W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)])
bind(K, 'CloseHandle', W.BOOL, [W.HANDLE])
bind(K, 'GetShortPathNameW', W.DWORD, [W.LPCWSTR,W.LPWSTR,W.DWORD])

def hwnd_pid(hwnd):
    p = W.DWORD()
    U.GetWindowThreadProcessId(hwnd, C.byref(p))
    return p.value

def exe_for_pid(pid):
    h = K.OpenProcess(0x1000, False, pid) # PROCESS_QUERY_LIMITED_INFORMATION only
    if not h:
        return None
    try:
        buf = C.create_unicode_buffer(32768)
        size = W.DWORD(len(buf))
        return buf.value if K.QueryFullProcessImageNameW(h,0,buf,C.byref(size)) else None
    finally:
        K.CloseHandle(h)

def all_windows():
    found = []
    cb = WNDENUM(lambda h,p: found.append(int(h)) is None)
    if not U.EnumWindows(cb, 0):
        raise C.WinError(C.get_last_error())
    return found

def children(hwnd):
    found = []
    cb = WNDENUM(lambda h,p: found.append(int(h)) is None)
    U.EnumChildWindows(hwnd, cb, 0)
    return found

def window_text(hwnd):
    buf = C.create_unicode_buffer(8192)
    U.GetWindowTextW(hwnd,buf,len(buf))
    return buf.value

def class_name(hwnd):
    buf = C.create_unicode_buffer(256)
    U.GetClassNameW(hwnd,buf,len(buf))
    return buf.value

def read_message(hwnd, msg, wparam=0, lparam=0, timeout=500):
    # Only read-only messages are accepted here. No generic message passthrough.
    if msg not in {0x000D,0x000E,0x00F0,0x0147,0x018B,0x018A,0x0189}:
        raise ValueError('Message is not in the read-only allowlist')
    result = UPTR()
    C.set_last_error(0)
    ok=U.SendMessageTimeoutW(hwnd,msg,wparam,lparam,0x0002,timeout,C.byref(result))
    if not ok:
        raise OSError(C.get_last_error(),f'Read message failed/timed out: {msg:#x}')
    return result.value

def control_text(hwnd):
    cls=class_name(hwnd)
    if cls.lower() in {'edit','static','button','combobox'}:
        buf=C.create_unicode_buffer(8192)
        try:
            read_message(hwnd,0x000D,len(buf),C.addressof(buf))
            return buf.value
        except OSError:
            return window_text(hwnd)
    return window_text(hwnd)

def describe(hwnd):
    cls=class_name(hwnd)
    item={'hwnd':int(hwnd),'pid':hwnd_pid(hwnd),'class':cls,
          'id':U.GetDlgCtrlID(hwnd),'text':control_text(hwnd),
          'visible':bool(U.IsWindowVisible(hwnd)),
          'enabled':bool(U.IsWindowEnabled(hwnd)),
          'owner':int(U.GetWindow(hwnd,4) or 0)}
    if cls.lower()=='button':
        try: item['check_state']=read_message(hwnd,0x00F0)
        except OSError as e: item['check_state_error']=str(e)
    if cls.lower()=='listbox':
        try:
            n=read_message(hwnd,0x018B)
            if n<10000:
                item['items']=[]
                for i in range(max(0,n-60),n):
                    size=read_message(hwnd,0x018A,i)
                    if size>8192: break
                    buf=C.create_unicode_buffer(size+1)
                    read_message(hwnd,0x0189,i,C.addressof(buf))
                    item['items'].append(buf.value)
        except OSError as e: item['items_error']=str(e)
    return item

def menu_items(menu, prefix=()):
    result=[]
    for i in range(max(0,U.GetMenuItemCount(menu))):
        buf=C.create_unicode_buffer(1024)
        U.GetMenuStringW(menu,i,buf,len(buf),0x400) # MF_BYPOSITION
        sub=U.GetSubMenu(menu,i)
        path=prefix+(buf.value,)
        if sub: result.extend(menu_items(sub,path))
        else: result.append({'id':U.GetMenuItemID(menu,i),'path':list(path)})
    return result

def inspect():
    windows=all_windows()
    pids={hwnd_pid(h) for h in windows if window_text(h)==EXPECTED_TITLE}
    if len(pids)!=1:
        raise RuntimeError(f'Expected exactly one XGPro PID; found {pids}')
    pid=pids.pop()
    exe=exe_for_pid(pid)
    if exe is None or Path(exe).resolve()!=EXPECTED_EXE.resolve():
        raise RuntimeError(f'Unexpected process image: {exe}')
    matches=[h for h in windows if hwnd_pid(h)==pid]
    main=[h for h in matches if window_text(h)==EXPECTED_TITLE and U.IsWindowVisible(h)]
    if len(main)!=1: raise RuntimeError('Main XGPro window is not unique and visible')
    return {'expected_exe':str(EXPECTED_EXE),'actual_exe':exe,'pid':pid,
        'exe_sha256':hashlib.sha256(EXPECTED_EXE.read_bytes()).hexdigest(),
        'main_hwnd':main[0],'foreground_hwnd':int(U.GetForegroundWindow() or 0),
        'windows':[dict(describe(h),children=[describe(c) for c in children(h)])
                   for h in matches if U.IsWindowVisible(h)],
        'menus':menu_items(U.GetMenu(main[0])),
        'hardware_mutation_commands_available':False}

def control_by_id(window, control_id):
    found=[c for c in window['children'] if c['id']==control_id and c['visible']]
    if len(found)!=1: raise RuntimeError(f'Control {control_id} not unique/visible')
    return found[0]

def normalized(text):
    return ' '.join(text.replace('&','').split())

def validate_scope(state):
    """Pure guard, also exercised by the negative tests. No messages are sent."""
    if state['exe_sha256']!=EXPECTED_SHA256: raise RuntimeError('XGPro executable hash changed')
    if Path(state['actual_exe']).resolve()!=EXPECTED_EXE.resolve(): raise RuntimeError('Wrong process image')
    mains=[w for w in state['windows'] if w['hwnd']==state['main_hwnd'] and w['text']==EXPECTED_TITLE]
    if len(mains)!=1: raise RuntimeError('Unexpected main window')
    main=mains[0]
    if not main['visible'] or main['pid']!=state['pid']: raise RuntimeError('Wrong main window/PID')
    if normalized(control_by_id(main,1030)['text'])!='AM27C010 @PLCC32': raise RuntimeError('Wrong chip profile')
    if control_by_id(main,1008)['text']!='0x20000 Bytes ( 131072 Bytes )': raise RuntimeError('Wrong memory size')
    for ctrl in (1258,1024,1290,1422):
        if control_by_id(main,ctrl).get('check_state')!=1:
            raise RuntimeError(f'Required 8bit/ALL/ZIF/PinDetect setting missing: {ctrl}')
    if control_by_id(main,1081)['text']!='00000000' or control_by_id(main,1082)['text']!='0001FFFF':
        raise RuntimeError('Unexpected address range')
    if 'T48 [TL866-3G]' not in control_by_id(main,8024)['text']:
        raise RuntimeError('Expected connected T48')
    return main

def summary(state):
    def short_control(c):
        return {k:c[k] for k in ('id','text','enabled','check_state','items') if k in c}
    modal_ids={1,2,1448,230,8084,1401,1559,1525,1071,65535,1058,1074,1075,1242}
    return {'pid':state['pid'],'exe_sha256':state['exe_sha256'],
        'windows':[{'hwnd':w['hwnd'],'text':w['text'],'class':w['class'],'enabled':w['enabled'],
           'children':[short_control(c) for c in w['children'] if c['id'] in
              (modal_ids if w['hwnd']!=state['main_hwnd'] else {1030,1008,1124,1024,1258,1422,8024})]}
           for w in state['windows']]}

def audit(action,state,details):
    OUTPUT.mkdir(parents=True,exist_ok=True)
    record={'utc':datetime.now(timezone.utc).isoformat(),'action':action,'pid':state['pid'],
        'exe_sha256':state['exe_sha256'],'details':details}
    with (OUTPUT/'controller_audit.jsonl').open('a',encoding='utf-8') as f:
        f.write(json.dumps(record,ensure_ascii=False)+'\n')

def _submit(state,target,command_id,button_hwnd=0):
    """Private dispatch. No generic command option exists on the CLI."""
    if command_id not in {1002,1005,1007,1,2}:
        raise RuntimeError('Command not in the read/save/verify allowlist')
    live=inspect()
    if (live['pid'],live['main_hwnd'],live['exe_sha256'])!=(state['pid'],state['main_hwnd'],state['exe_sha256']):
        raise RuntimeError('Application identity changed before dispatch')
    main=validate_scope(live)
    old=[w for w in state['windows'] if w['hwnd']==target]
    current=[w for w in live['windows'] if w['hwnd']==target]
    if len(old)!=1 or len(current)!=1: raise RuntimeError('Target window identity changed')
    before=old[0]; now=current[0]
    if any(before[k]!=now[k] for k in ('class','text','owner','pid')) or not now['enabled']:
        raise RuntimeError('Window class/title/owner/PID/enabled changed')
    if target==main['hwnd']:
        allowed={1002:('Device(D)','Read...(R)'),1005:('Device(D)','Verify (V)'),
                 1007:('File(F)','Save(S) Ctrl+S')}
        if command_id not in allowed or button_hwnd or len(live['windows'])!=1:
            raise RuntimeError('Unexpected main-menu command/context')
        matches=[tuple(normalized(p) for p in e['path']) for e in live['menus'] if e['id']==command_id]
        if matches!=[allowed[command_id]]: raise RuntimeError('Exact menu identity changed')
    else:
        if now['class']!='#32770' or now['owner']!=main['hwnd'] or len(live['windows'])!=2:
            raise RuntimeError('Unexpected modal scope')
        if now['text'].startswith('Chip Read ') and '13.16' in now['text'] and 'T48 [TL866-3G]' in now['text']:
            allowed={1:'Read',2:'BACK'}
        elif now['text'].startswith('Chip Verify ') and '13.16' in now['text'] and 'T48 [TL866-3G]' in now['text']:
            allowed={1:'Verify',2:'BACK'}
        elif now['text']=='Save to File':
            allowed={1:'Save As'}
            if control_by_id(now,1559)['text']!=control_by_id(before,1559)['text']:
                raise RuntimeError('Export filename changed before dispatch')
            if control_by_id(now,1525)['text']!='Binary (BIN)' or control_by_id(now,1071).get('check_state')!=1:
                raise RuntimeError('Export format/buffer changed before dispatch')
        elif now['text']=='Xgpro_Programmer':
            if control_by_id(now,65535)['text']!=control_by_id(before,65535)['text']:
                raise RuntimeError('Information message changed')
            if not control_by_id(now,65535)['text'].startswith('File has been saved to:'):
                raise RuntimeError('Only saved-file success information may be acknowledged')
            allowed={2:'OK'}
        else: raise RuntimeError('Unknown dialog; no automatic confirmation')
        if now['text'].startswith(('Chip Read ','Chip Verify ')) and command_id==1:
            if control_by_id(now,1401).get('check_state')!=1:
                raise RuntimeError('FLASH selection changed before dispatch')
        button=control_by_id(now,command_id)
        if command_id not in allowed or button['text']!=allowed[command_id] or button['class']!='Button' or not button['enabled']:
            raise RuntimeError('Button ID/text/class/enabled mismatch')
        if button['hwnd']!=button_hwnd or not U.IsChild(target,button_hwnd) or U.GetDlgCtrlID(button_hwnd)!=command_id:
            raise RuntimeError('Button handle/ancestry/ID changed')
    if not U.IsWindow(target) or hwnd_pid(target)!=state['pid']:
        raise RuntimeError('Target HWND/PID changed')
    if button_hwnd and (not U.IsWindow(button_hwnd) or hwnd_pid(button_hwnd)!=state['pid']):
        raise RuntimeError('Button HWND/PID changed')
    if not U.PostMessageW(target,0x0111,command_id,button_hwnd):
        raise C.WinError(C.get_last_error())

def open_operation(operation):
    state=inspect(); main=validate_scope(state)
    if not main['enabled'] or any(w['hwnd']!=main['hwnd'] for w in state['windows']):
        raise RuntimeError('Close/inspect the current modal before opening an operation')
    if operation in {'open-save','open-verify'}:
        receipt_path=OUTPUT/'last_successful_read.json'
        if not receipt_path.exists(): raise RuntimeError('First perform a successful controller Read and close-read')
        validate_read_receipt(state,json.loads(receipt_path.read_text(encoding='utf-8')))
    command,first,last={
        'open-read':(1002,'Device(D)','Read...(R)'),
        'open-verify':(1005,'Device(D)','Verify (V)'),
        'open-save':(1007,'File(F)','Save(S) Ctrl+S'),
    }[operation]
    entries=[m for m in state['menus'] if m['id']==command]
    if len(entries)!=1 or tuple(normalized(p) for p in entries[0]['path'])!=(first,last):
        raise RuntimeError('Unexpected menu command identity')
    audit(operation,state,{'command_id':command,'menu':entries[0]})
    _submit(state,main['hwnd'],command)
    time.sleep(.25)
    return inspect()

def chip_dialog_action(operation='Read',start=False):
    if operation not in {'Read','Verify'}: raise ValueError('Unsupported chip operation')
    state=inspect(); main=validate_scope(state)
    dialogs=[w for w in state['windows'] if w['class']=='#32770' and w['text'].startswith('Chip '+operation+' ')]
    if len(dialogs)!=1: raise RuntimeError('Expected exactly one Chip '+operation+' dialog')
    dialog=dialogs[0]
    if dialog['owner']!=main['hwnd'] or dialog['pid']!=state['pid'] or not dialog['enabled']:
        raise RuntimeError('Chip operation owner/process mismatch')
    if any(w['hwnd'] not in {main['hwnd'],dialog['hwnd']} for w in state['windows']):
        raise RuntimeError('Unexpected additional dialog; no automatic confirmation')
    if '13.16' not in dialog['text'] or 'T48 [TL866-3G]' not in dialog['text']:
        raise RuntimeError('Read dialog version/programmer mismatch')
    expected=operation if start else 'BACK'
    button=control_by_id(dialog,1 if start else 2)
    if button['class']!='Button' or button['text']!=expected or not button['enabled']:
        raise RuntimeError('Unexpected/disabled read dialog button')
    if start:
        flash=control_by_id(dialog,1401)
        if flash['text']!='FLASH' or flash.get('check_state')!=1:
            raise RuntimeError('FLASH range is not selected')
    elif operation=='Read':
        label=control_by_id(dialog,1448)['text']
        logs=control_by_id(dialog,230).get('items',[])
        if label=='Read successful !' and 'Read Finished!' in logs and any('Reading FLASH ...Succeeded.' in line for line in logs):
            receipt={'utc':datetime.now(timezone.utc).isoformat(),'pid':state['pid'],
                'main_hwnd':state['main_hwnd'],'exe_sha256':state['exe_sha256'],
                'buffer_checksum':control_by_id(main,1124)['text'],'read_label':label,'read_log':logs}
            OUTPUT.mkdir(parents=True,exist_ok=True)
            (OUTPUT/'last_successful_read.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
            audit('read-success',state,receipt)
    audit(('start-' if start else 'close-')+operation.lower(),state,{'dialog':dialog['text'],'button':expected})
    _submit(state,dialog['hwnd'],button['id'],button['hwnd'])
    time.sleep(.25)
    return inspect()

def validate_read_receipt(state,receipt,now=None):
    main=validate_scope(state)
    if any(receipt[k]!=state[k] for k in ('pid','main_hwnd','exe_sha256')):
        raise RuntimeError('Read receipt belongs to a different app session')
    if receipt.get('read_label')!='Read successful !' or 'Read Finished!' not in receipt.get('read_log',[]) or not any(
            'Reading FLASH ...Succeeded.' in line for line in receipt.get('read_log',[])):
        raise RuntimeError('Read receipt does not record a successful full Read')
    if receipt.get('buffer_checksum')!=control_by_id(main,1124)['text']:
        raise RuntimeError('Buffer checksum changed since the successful Read')
    age=((now or datetime.now(timezone.utc))-datetime.fromisoformat(receipt['utc'])).total_seconds()
    if not 0<=age<=600: raise RuntimeError('Successful Read receipt is stale; obtain a fresh Read')

def one_owned_dialog(state,title):
    main=validate_scope(state)
    ds=[w for w in state['windows'] if w['class']=='#32770' and w['text']==title]
    if len(ds)!=1: raise RuntimeError(f'Expected exactly one {title} dialog')
    dialog=ds[0]
    if dialog['owner']!=main['hwnd'] or dialog['pid']!=state['pid'] or not dialog['enabled']:
        raise RuntimeError('Dialog ownership/enabled state mismatch')
    # Do not act while another visible top-level dialog or warning is present.
    if any(w['hwnd'] not in {main['hwnd'],dialog['hwnd']} for w in state['windows']):
        raise RuntimeError('Unexpected additional dialog; no automatic confirmation')
    return dialog

def _short_existing(path):
    buf=C.create_unicode_buffer(32768)
    if not K.GetShortPathNameW(str(path),buf,len(buf)):
        raise C.WinError(C.get_last_error())
    return buf.value

def prepare_save():
    state=inspect(); dialog=one_owned_dialog(state,'Save to File')
    if control_by_id(dialog,1525)['text']!='Binary (BIN)':
        raise RuntimeError('Only Binary (BIN) export is allowed')
    if control_by_id(dialog,1071).get('check_state')!=1:
        raise RuntimeError('Expected DEFAULT buffer selection')
    edit=control_by_id(dialog,1559)
    if edit['class']!='Edit' or not edit['enabled']: raise RuntimeError('Filename edit mismatch')
    button=control_by_id(dialog,1)
    if button['text']!='Save As' or not button['enabled']: raise RuntimeError('Save As button mismatch')
    OUTPUT.mkdir(parents=True,exist_ok=True)
    name='4326_live_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]+'.BIN'
    destination=(OUTPUT/name).resolve()
    if not destination.is_relative_to(OUTPUT.resolve()) or destination.exists():
        raise RuntimeError('Export path is not a new file in the dedicated output folder')
    gui_path=_short_existing(OUTPUT)+'\\'+name
    if hwnd_pid(edit['hwnd'])!=state['pid'] or U.GetDlgCtrlID(edit['hwnd'])!=1559 or not U.IsChild(dialog['hwnd'],edit['hwnd']):
        raise RuntimeError('Filename edit handle changed')
    buf=C.create_unicode_buffer(gui_path)
    result=UPTR()
    if not U.SendMessageTimeoutW(edit['hwnd'],0x000C,0,C.addressof(buf),2,1000,C.byref(result)):
        raise OSError('Unable to set the validated save filename')
    audit('prepare-save',state,{'destination':str(destination),'gui_path':gui_path})
    refreshed=inspect(); d=one_owned_dialog(refreshed,'Save to File')
    if control_by_id(d,1559)['text']!=gui_path: raise RuntimeError('Save filename was not applied exactly')
    pending={'pid':state['pid'],'main_hwnd':state['main_hwnd'],'dialog_hwnd':dialog['hwnd'],
        'destination':str(destination),'gui_path':gui_path,'exe_sha256':state['exe_sha256']}
    (OUTPUT/'pending_save.json').write_text(json.dumps(pending,indent=2),encoding='utf-8')
    return refreshed

def commit_save_new():
    pending=json.loads((OUTPUT/'pending_save.json').read_text(encoding='utf-8'))
    state=inspect(); dialog=one_owned_dialog(state,'Save to File')
    if (state['pid'],state['main_hwnd'],dialog['hwnd'],state['exe_sha256'])!=(
        pending['pid'],pending['main_hwnd'],pending['dialog_hwnd'],pending['exe_sha256']):
        raise RuntimeError('Save dialog/process changed')
    dest=Path(pending['destination']).resolve()
    if not dest.is_relative_to(OUTPUT.resolve()) or dest.exists(): raise RuntimeError('Refusing overwrite/outside output')
    if control_by_id(dialog,1559)['text']!=pending['gui_path']:
        raise RuntimeError('Save path has changed')
    if control_by_id(dialog,1525)['text']!='Binary (BIN)' or control_by_id(dialog,1071).get('check_state')!=1:
        raise RuntimeError('Save format/buffer selection changed')
    button=control_by_id(dialog,1)
    if button['class']!='Button' or button['text']!='Save As' or not button['enabled']:
        raise RuntimeError('Save As button mismatch')
    audit('save-new',state,{'destination':str(dest),'command_id':1})
    _submit(state,dialog['hwnd'],1,button['hwnd'])
    for _ in range(40):
        time.sleep(.1)
        if dest.exists() and dest.stat().st_size==0x20000: break
    if not dest.exists(): raise RuntimeError('Export not created; inspect application dialogs')
    data=dest.read_bytes()
    metadata={'path':str(dest),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
        'byte_sum_hex':f'0x{sum(data):08X}'}
    dest.with_suffix('.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    if len(data)!=0x20000: raise RuntimeError('Export is not exactly 128 KiB')
    print(json.dumps({'export':metadata},ensure_ascii=True))
    return inspect()

def acknowledge_saved_file():
    pending=json.loads((OUTPUT/'pending_save.json').read_text(encoding='utf-8'))
    state=inspect(); dialog=one_owned_dialog(state,'Xgpro_Programmer')
    expected='File has been saved to:'+pending['gui_path']
    if control_by_id(dialog,65535)['text']!=expected:
        raise RuntimeError('Not the exact successful-save information message')
    dest=Path(pending['destination'])
    if not dest.exists() or dest.stat().st_size!=0x20000:
        raise RuntimeError('The saved file is absent or has wrong size')
    button=control_by_id(dialog,2)
    if button['class']!='Button' or button['text']!='OK' or not button['enabled']:
        raise RuntimeError('Unexpected success-info acknowledgement')
    audit('ack-save',state,{'message':expected,'saved_sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
    _submit(state,dialog['hwnd'],2,button['hwnd'])
    time.sleep(.2)
    return inspect()

@contextmanager
def instance_lock():
    """Serialize separate controller invocations without a persistent stale lock."""
    OUTPUT.mkdir(parents=True,exist_ok=True)
    with (OUTPUT/'controller.lock').open('a+b') as stream:
        if stream.seek(0,2)==0: stream.write(b'0'); stream.flush()
        stream.seek(0)
        try: msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as exc: raise RuntimeError('Another controller invocation is active') from exc
        try: yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)

def execute_action(args):
    if args.output:
        if args.output.exists(): raise FileExistsError(args.output)
        if not args.output.resolve().is_relative_to(OUTPUT.resolve()):
            raise RuntimeError('Snapshot output must stay inside the dedicated output folder')
    if args.action.startswith('open-'): state=open_operation(args.action)
    elif args.action=='start-read': state=chip_dialog_action('Read',start=True)
    elif args.action=='close-read': state=chip_dialog_action('Read',start=False)
    elif args.action=='start-verify': state=chip_dialog_action('Verify',start=True)
    elif args.action=='close-verify': state=chip_dialog_action('Verify',start=False)
    elif args.action=='prepare-save': state=prepare_save()
    elif args.action=='save-new': state=commit_save_new()
    elif args.action=='ack-save': state=acknowledge_saved_file()
    else: state=inspect()
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary(state),ensure_ascii=True,indent=2))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',choices=['inspect','open-read','open-verify','open-save','start-read','close-read','start-verify','close-verify','prepare-save','save-new','ack-save'],default='inspect')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with instance_lock(): execute_action(args)

if __name__=='__main__': main()

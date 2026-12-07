"""Negative guard tests. These tests never send a window message or touch USB."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import xgpro_readonly as x
from datetime import datetime,timezone,timedelta

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.state=json.loads((x.OUTPUT/'native_inspect_01.json').read_text(encoding='utf-8'))
    def main(self):
        return next(w for w in self.state['windows'] if w['hwnd']==self.state['main_hwnd'])
    def ctrl(self,cid):
        return next(c for c in self.main()['children'] if c['id']==cid and c['visible'])
    def test_verified_fixture(self):
        x.validate_scope(self.state)
    def test_reject_other_executable(self):
        self.state['actual_exe']=r'C:\Other\Xgpro.exe'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_other_hash(self):
        self.state['exe_sha256']='0'*64
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_other_pid(self):
        self.main()['pid']+=1
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_title(self):
        self.main()['text']='Xgpro v12.00'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_chip(self):
        self.ctrl(1030)['text']='W49F002U @PLCC32'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_size(self):
        self.ctrl(1008)['text']='0x40000 Bytes ( 262144 Bytes )'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_partial_range(self):
        self.ctrl(1024)['check_state']=0
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_start(self):
        self.ctrl(1081)['text']='00000100'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_end(self):
        self.ctrl(1082)['text']='0000FFFF'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_pin_detect_off(self):
        self.ctrl(1422)['check_state']=0
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_wrong_programmer(self):
        self.ctrl(8024)['text']='Default Programmer(1): T56'
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_reject_duplicate_control(self):
        self.main()['children'].append(copy.deepcopy(self.ctrl(1030)))
        with self.assertRaises(RuntimeError): x.validate_scope(self.state)
    def test_no_program_erase_firmware_ids(self):
        for forbidden in [1003,32796,32771,32800,32821,32798,32847]:
            with self.subTest(command=forbidden):
                with self.assertRaises(RuntimeError): x._submit(self.state,0,forbidden)
    def test_read_message_blocks_action_messages(self):
        for message in [0x0111,0x000C,0x00F5]:
            with self.subTest(message=message):
                with self.assertRaises(ValueError): x.read_message(0,message)

class DispatchTests(unittest.TestCase):
    class FakeUser32:
        def __init__(self,ancestry=True,button_id=1):
            self.ancestry=ancestry; self.button_id=button_id; self.sent=[]
        def IsChild(self,parent,child): return self.ancestry
        def IsWindow(self,hwnd): return True
        def GetDlgCtrlID(self,hwnd): return self.button_id
        def PostMessageW(self,*args): self.sent.append(args); return True
    def setUp(self):
        self.before=json.loads((x.OUTPUT/'read_dialog_02.json').read_text(encoding='utf-8'))
        self.live=copy.deepcopy(self.before)
        self.target=next(w for w in self.before['windows'] if w['text'].startswith('Chip Read '))
        self.button=next(c for c in self.target['children'] if c['id']==1)
        self.fake=self.FakeUser32()
    def current_target(self):
        return next(w for w in self.live['windows'] if w['hwnd']==self.target['hwnd'])
    def run_submit(self):
        with patch.object(x,'inspect',return_value=self.live),patch.object(x,'U',self.fake),patch.object(x,'hwnd_pid',return_value=self.before['pid']):
            x._submit(self.before,self.target['hwnd'],1,self.button['hwnd'])
    def denied(self):
        with self.assertRaises(RuntimeError): self.run_submit()
        self.assertEqual(self.fake.sent,[])
    def test_confirmed_read_posts_only_read(self):
        self.run_submit()
        self.assertEqual(self.fake.sent,[(self.target['hwnd'],0x0111,1,self.button['hwnd'])])
    def test_reused_hwnd_other_title(self):
        self.current_target()['text']='Chip Program'
        self.denied()
    def test_reused_hwnd_other_class(self):
        self.current_target()['class']='OtherClass'
        self.denied()
    def test_changed_owner(self):
        self.current_target()['owner']=123
        self.denied()
    def test_disabled_dialog(self):
        self.current_target()['enabled']=False
        self.denied()
    def test_other_warning_is_not_confirmed(self):
        self.live['windows'].append(dict(self.current_target(),hwnd=123456,text='Warning'))
        self.denied()
    def test_button_id_reused_for_program(self):
        next(c for c in self.current_target()['children'] if c['id']==1)['text']='Program'
        self.denied()
    def test_flash_selection_changed(self):
        next(c for c in self.current_target()['children'] if c['id']==1401)['check_state']=0
        self.denied()
    def test_button_handle_reused(self):
        next(c for c in self.current_target()['children'] if c['id']==1)['hwnd']+=1
        self.denied()
    def test_button_parent_changed(self):
        self.fake.ancestry=False
        self.denied()
    def test_native_button_id_changed(self):
        self.fake.button_id=1003
        self.denied()
    def test_same_title_different_pid(self):
        self.live['pid']+=1
        self.denied()

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.state=json.loads((x.OUTPUT/'native_inspect_01.json').read_text(encoding='utf-8'))
        main=next(w for w in self.state['windows'] if w['hwnd']==self.state['main_hwnd'])
        checksum=next(c['text'] for c in main['children'] if c['id']==1124 and c['visible'])
        self.now=datetime.now(timezone.utc)
        self.receipt={'utc':self.now.isoformat(),'pid':self.state['pid'],
            'main_hwnd':self.state['main_hwnd'],'exe_sha256':self.state['exe_sha256'],
            'buffer_checksum':checksum,'read_label':'Read successful !',
            'read_log':['Reading FLASH ...Succeeded. Time : 1031ms','Read Finished!']}
    def test_valid_receipt(self):
        x.validate_read_receipt(self.state,self.receipt,self.now)
    def test_old_receipt(self):
        self.receipt['utc']=(self.now-timedelta(minutes=11)).isoformat()
        with self.assertRaises(RuntimeError): x.validate_read_receipt(self.state,self.receipt,self.now)
    def test_receipt_other_session(self):
        self.receipt['pid']+=1
        with self.assertRaises(RuntimeError): x.validate_read_receipt(self.state,self.receipt,self.now)
    def test_receipt_changed_buffer(self):
        self.receipt['buffer_checksum']='0x01FE 0000'
        with self.assertRaises(RuntimeError): x.validate_read_receipt(self.state,self.receipt,self.now)
    def test_receipt_read_not_succeeded(self):
        self.receipt['read_log']=['Read Finished!']
        with self.assertRaises(RuntimeError): x.validate_read_receipt(self.state,self.receipt,self.now)

if __name__=='__main__': unittest.main()

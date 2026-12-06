"""Windows process scans must refresh a cached PID before filtering its name."""
import unittest
from unittest import mock
from strata_control import procs


class ReusedWindowsPid(unittest.TestCase):
    def scan(self, fresh_name, parent_alive=False):
        class Error(Exception): pass
        class NoSuch(Error): pass
        old = mock.Mock(pid=7000, info={'pid':7000, 'name':'old-process.exe'})
        old.is_running.return_value = False
        engine = r'C:\Strata\engine.exe'
        fresh = mock.Mock(pid=7000)
        fresh.as_dict.side_effect = lambda attrs: ({'pid':7000,'name':fresh_name} if 'name' in attrs else
            {'pid':7000,'ppid':5000,'create_time':100.,'cmdline':[engine,'--serve']})
        fresh.exe.return_value = engine
        me = mock.Mock(**{'parents.return_value':[]})
        parent = mock.Mock(**{'name.return_value':'parent','create_time.return_value':90.,'status.return_value':'running'})
        fake = mock.Mock(Error=Error, NoSuchProcess=NoSuch, STATUS_ZOMBIE='zombie')
        def process(pid=None):
            if pid is None: return me
            if pid == 7000: return fresh
            if pid == 5000 and parent_alive: return parent
            raise NoSuch()
        fake.Process.side_effect = process
        fake.process_iter.return_value = [old]
        with mock.patch.object(procs,'WINDOWS',True), mock.patch.object(procs,'psutil',fake), \
             mock.patch.object(procs,'same_file',return_value=True), mock.patch.object(procs,'_short_name',return_value=None), \
             mock.patch.object(procs,'identify',side_effect=lambda pid: ('ident',pid)):
            return procs.orphans_of(engine), fresh

    def test_reused_pid_with_new_engine_name_is_found(self):
        found, fresh = self.scan('engine.exe')
        self.assertEqual(found, [('ident',7000)])
        self.assertGreaterEqual(fresh.as_dict.call_count, 2)

    def test_reused_pid_with_different_name_is_not_touched(self):
        found, fresh = self.scan('not-engine.exe')
        self.assertEqual(found, [])
        fresh.exe.assert_not_called()

    def test_fresh_engine_with_live_parent_is_never_an_orphan(self):
        found, _ = self.scan('engine.exe', parent_alive=True)
        self.assertEqual(found, [])

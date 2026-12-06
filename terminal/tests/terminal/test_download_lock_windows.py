"""A transient Windows directory deletion must not break the download queue."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from strata_control import download_service as svc


class QueueLockWindows(unittest.TestCase):
    def test_transient_access_denial_is_retried(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(svc, 'folder', return_value=Path(root) / 'downloads'), mock.patch.object(svc, 'WIN', True):
            mkdir = Path.mkdir
            attempts = []

            def transient(path, *args, **kwargs):
                if path.name == 'queue.lock' and not attempts:
                    attempts.append(1)
                    err = PermissionError(13, 'temporarily unavailable')
                    err.winerror = 5
                    raise err
                return mkdir(path, *args, **kwargs)

            with mock.patch.object(Path, 'mkdir', transient):
                with svc._locked(timeout=1):
                    self.assertTrue((Path(root) / 'downloads' / 'queue.lock').is_dir())
            self.assertEqual(len(attempts), 1)

    def test_persistent_access_denial_is_not_silenced(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.object(svc, 'folder', return_value=Path(root) / 'downloads'), mock.patch.object(svc, 'WIN', True):
            mkdir = Path.mkdir

            def denied(path, *args, **kwargs):
                if path.name == 'queue.lock':
                    err = PermissionError(13, 'access denied')
                    err.winerror = 5
                    raise err
                return mkdir(path, *args, **kwargs)

            with mock.patch.object(Path, 'mkdir', denied), self.assertRaises(PermissionError):
                with svc._locked(timeout=0.05):
                    self.fail('permanent denial must not acquire the lock')

import threading
import unittest
from unittest import mock

from dmoj.packet import PacketManager


class FakeJudge:
    def __init__(self, grading):
        self.grading = grading


class PacketDrainTest(unittest.TestCase):
    def make_manager(self, grading=False):
        manager = PacketManager.__new__(PacketManager)
        manager.conn = None
        manager._closed = True
        manager.judge = FakeJudge(grading)
        manager._drain_acknowledged = threading.Event()
        manager._send_packet = mock.Mock()
        return manager

    def test_drain_asks_site_to_stop_sending_submissions(self):
        manager = self.make_manager()
        manager._drain_acknowledged.set()

        manager.drain()

        manager._send_packet.assert_called_once_with({'name': 'drain'})

    def test_acknowledgement_packet_is_recorded(self):
        manager = self.make_manager()

        manager._receive_packet({'name': 'drain-acknowledged'})

        self.assertTrue(manager._drain_acknowledged.is_set())

    def test_drain_waits_for_the_current_submission(self):
        manager = self.make_manager(grading=True)
        manager._drain_acknowledged.set()
        threading.Timer(0.5, lambda: setattr(manager.judge, 'grading', False)).start()

        with mock.patch('dmoj.packet.time.sleep', side_effect=lambda _: threading.Event().wait(0.1)):
            manager.drain()

        self.assertFalse(manager.judge.grading)

    def test_drain_continues_without_acknowledgement(self):
        manager = self.make_manager()

        with mock.patch.object(manager._drain_acknowledged, 'wait', return_value=False) as wait:
            with self.assertLogs('dmoj.packet', level='WARNING'):
                manager.drain()

        wait.assert_called_once_with(10)

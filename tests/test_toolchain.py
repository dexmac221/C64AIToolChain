import contextlib
import io
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import Mock, patch

import async_agent_control as control
import reload_game as reload
import system2_ollama as system2
from policy_io import atomic_json, validate_patch
from vice_monitor import ViceMonitor, parse_monitor_bytes


class ToolchainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def prg(self, entry=2061):
        path = self.root / 'game.prg'
        line = b'\x0b\x08\x0a\x00\x9e' + str(entry).encode() + b'\x00\x00\x00'
        path.write_bytes(b'\x01\x08' + line + bytes(range(32)))
        return path

    def test_sys_entrypoints_and_explicit_requirement(self):
        for entry in (2061, 2064):
            self.assertEqual(reload.detect_start_address(self.prg(entry)), entry)
        path = self.root / 'raw.prg'
        path.write_bytes(b'\x00\x20\x60')
        with self.assertRaisesRegex(ValueError, '--start'):
            reload.detect_start_address(path)

    def test_reject_sys_expression_and_outside_payload(self):
        path = self.prg()
        data = path.read_bytes().replace(b'2061', b'9999')
        path.write_bytes(data)
        with self.assertRaises(ValueError): reload.detect_start_address(path)
        path.write_bytes(b'\x01\x08\x0d\x08\x0a\x00\x9e2061+1\x00\x00\x00\x60')
        with self.assertRaises(ValueError): reload.detect_start_address(path)

    def test_directory_resolution(self):
        path = self.prg()
        self.assertEqual(reload.resolve_prg_path(str(self.root)), str(path))
        (self.root/'another.prg').write_bytes(path.read_bytes())
        self.assertIsNone(reload.resolve_prg_path(str(self.root)))

    def test_missing_truncated_and_zero_memory(self):
        for text in ('', '>C:0400  01 02\n(C:$080d) ', '>C:0401  00 00\n'):
            with self.assertRaises(OSError): parse_monitor_bytes(text, 0x400, 4)
        self.assertEqual(parse_monitor_bytes('>C:0400  00 00 00 00  ....', 0x400, 4), [0]*4)

    def test_split_prompt_and_empty_connection(self):
        monitor = ViceMonitor(timeout=0.1)
        sock = Mock()
        sock.recv.side_effect = [b'>C:0400  00 00\n(C:', b'$080d) ']
        self.assertIn('0400', monitor._read_available(sock))
        for replies in ([b''], [socket.timeout()], [b'>C:0400  00\n', socket.timeout()]):
            sock.recv.side_effect = replies
            with self.assertRaises(OSError): monitor._read_available(sock)

    def test_error_response(self):
        sock = Mock()
        sock.recv.return_value = b'ERROR -- Cannot open file\n(C:$080d) '
        with self.assertRaises(OSError): ViceMonitor()._read_available(sock)

    def test_reload_never_starts_on_missing_or_wrong_readback(self):
        path = self.prg()
        for response in ('', '>C:0801  00 00\n(C:$080d) '):
            monitor = Mock()
            monitor.__enter__ = Mock(return_value=monitor)
            monitor.__exit__ = Mock(return_value=False)
            monitor.command_sequence.side_effect = lambda commands, **kw: {c:response for c in commands}
            with patch.object(reload, 'ViceMonitor', return_value=monitor), contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(reload.reload_game(path))
            monitor.start.assert_not_called()

    def test_reload_verifies_bytes_then_starts_detected_entry(self):
        path = self.prg()
        address, payload = reload.read_prg(path)
        dump = '\n'.join(f'>C:{address+i:04x}  '+payload[i:i+16].hex(' ') for i in range(0,len(payload),16))
        monitor = Mock()
        monitor.__enter__ = Mock(return_value=monitor)
        monitor.__exit__ = Mock(return_value=False)
        monitor.command_sequence.side_effect = lambda commands, **kw: {c:dump for c in commands}
        with patch.object(reload, 'ViceMonitor', return_value=monitor), contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(reload.reload_game(path))
        monitor.start.assert_called_once_with(0x080d)
        self.assertFalse(monitor.command_sequence.call_args.kwargs['resume'])

    def test_paused_transaction_requires_managed_lifetime(self):
        with patch('vice_monitor.socket.create_connection') as connect:
            with self.assertRaisesRegex(RuntimeError, 'context'):
                ViceMonitor().command('r', resume=False)
            connect.assert_not_called()

    def test_load_verify_start_use_one_connection(self):
        sock = Mock()
        sock.recv.return_value = b''
        with patch('vice_monitor.socket.create_connection', return_value=sock) as connect:
            with ViceMonitor() as monitor:
                with patch.object(monitor, '_drain_greeting'), patch.object(monitor, '_read_available', return_value='(C:$080d) '):
                    monitor.command_sequence(['bank ram', 'm 0801 080f'], resume=False)
                    sock.close.assert_not_called()
                    monitor.start(0x080d)
            connect.assert_called_once()
            sent = [call.args[0] for call in sock.sendall.call_args_list]
            self.assertEqual(sent[-1], b'g 080d\n')
            sock.shutdown.assert_called_once_with(socket.SHUT_WR)
            sock.close.assert_called_once()

    def test_error_reset_precedes_socket_close(self):
        sock = Mock()
        sock.recv.return_value = b''
        with patch('vice_monitor.socket.create_connection', return_value=sock):
            with self.assertRaises(ValueError):
                with ViceMonitor(reset_on_error=True) as monitor:
                    with patch.object(monitor, '_drain_greeting'), patch.object(monitor, '_read_available', return_value='(C:$080d) '):
                        monitor.command('r', resume=False)
                        raise ValueError('readback mismatch')
        self.assertEqual(sock.sendall.call_args.args[0], b'reset 0\n')
        sock.close.assert_called_once()

    def test_delayed_greeting_is_not_command_acknowledgment(self):
        sock = Mock()
        monitor = ViceMonitor()
        replies = ['(C:$080d) ', '  ADDR A X Y\n.;080d 00 00 00 00 00\n(C:$080d) ']
        with patch.object(monitor, '_read_available', side_effect=replies) as read:
            monitor._drain_greeting(sock)
            self.assertEqual(read.call_count, 2)
        sock.sendall.assert_called_once_with(b'r\n')

    def test_memory_controls_are_released_in_emulated_ram(self):
        monitor = Mock()
        adapter = control.ControlAdapter('vice-memory', monitor)
        adapter.apply({'fire'})
        adapter.release_all()
        adapter.release_all()
        monitor.command.assert_called_once_with('> 033c 00')

    def test_live_loop_observes_policy_update_on_next_sample(self):
        path = self.root/'policy.json'
        control.save_policy(path, control.HeuristicPolicy())
        sprites = [control.SpriteState(i,128,128,False) for i in range(8)]
        state = control.FrameState(0,0,0,0,0,0,[0]*8,sprites,'empty',[0]*32)
        targets = []
        def choose(frame, policy):
            targets.append(policy.target_y)
            return set()
        def capture(*args, **kwargs):
            system2.apply_policy_patch(path, {'target_y':180})
            return state
        argv = ['async_agent_control.py','--max-frames','2','--interval','0',
                '--unsafe-fast','--policy',str(path),'--lock',str(self.root/'lock')]
        with patch('sys.argv',argv), patch.object(control,'ViceMonitor'), \
             patch.object(control,'wait_for_monitor'), patch.object(control,'read_state',side_effect=capture), \
             patch.object(control.System1Policy,'choose_action',side_effect=choose), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(control.main(),0)
        self.assertEqual(targets,[128,128,180,180])

    def test_policy_types_and_ranges(self):
        for patch_data in ({'danger_radius_x':'bad'}, {'danger_radius_x':0},
                           {'target_y':True}, {'target_y':128.5}, {'target_y':256},
                           {'fire_when_aligned':'false'}, {'frustration_decay':float('nan')},
                           {'threat_weight':float('inf')}, [], {'threat_weight':-1}):
            with self.subTest(patch=patch_data), self.assertRaises(ValueError):
                validate_patch(patch_data)
        self.assertEqual(validate_patch({'target_y':200, 'unrecognized':123}), {'target_y':200})

    def test_system2_update_visible_without_restart_and_invalid_edit_preserved(self):
        path = self.root/'policy.json'
        current = control.load_policy(path)
        system2.apply_policy_patch(path, {'target_y':180, 'collision_weight':1.0})
        updated = control.refresh_policy(path, current, control.HeuristicPolicy())
        self.assertEqual(updated.target_y,180)
        self.assertEqual(updated.collision_weight,1.0)
        for bad in ('{', '{"target_y":"oops"}', '[]'):
            path.write_text(bad)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertIs(control.refresh_policy(path,updated,control.HeuristicPolicy()),updated)

    def test_invalid_patch_never_published(self):
        path = self.root/'policy.json'
        atomic_json(path, {'target_y':128})
        original = path.read_bytes()
        with self.assertRaises(ValueError): system2.apply_policy_patch(path, {'target_y':'bad'})
        self.assertEqual(path.read_bytes(), original)
        with self.assertRaises(ValueError): atomic_json(path, {'target_y':float('nan')})
        self.assertEqual(path.read_bytes(), original)

    def test_legacy_reload_delegates(self):
        import ai_toolchain
        path = self.prg()
        with patch.object(reload,'reload_game',return_value=True) as run:
            self.assertTrue(ai_toolchain.reload_program(str(self.root)))
            run.assert_called_once_with(str(path))


if __name__ == '__main__':
    unittest.main()

#!/usr/bin/env python3
"""Opt-in live VICE check; launches and always stops its own isolated emulator.
Run from repository root: python3 -B tests/vice_smoke.py
No network model calls are made by this check.
"""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reload_game import reload_game
from vice_monitor import ViceMonitor


def clock_sample(monitor):
    before = time.monotonic()
    reply = monitor.command('r')
    after = time.monotonic()
    row = next(line for line in reply.splitlines() if line.startswith('.;'))
    return {'time': (before + after) / 2, 'cycles': int(row.split()[-1]), 'registers': reply}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=6521)
    parser.add_argument('--out', type=Path, default=ROOT/'articles/codex-evidence')
    parser.add_argument('--build-root', type=Path, default=ROOT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    # Do not accidentally test/terminate another person's monitor.
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', args.port))
    logpath = args.out/'vice-smoke.log'
    env = {k: v for k, v in os.environ.items() if k not in (
        'LD_LIBRARY_PATH','GTK_PATH','GIO_MODULE_DIR','GTK_IM_MODULE_FILE','GDK_PIXBUF_MODULE_FILE')}
    command = ['x64','-default','-pal','+sound','+warp','+autostart-warp','-speed','100',
               '-remotemonitor','-remotemonitoraddress',f'ip4://127.0.0.1:{args.port}']
    results = {'command': command, 'games': [], 'failures': []}
    stop = threading.Event()
    with logpath.open('w') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=log)
        def watchdog():
            started = time.monotonic()
            while not stop.wait(0.1):
                if logpath.stat().st_size > 100000 or time.monotonic()-started > 50:
                    results['failures'].append('watchdog: excessive log output or duration')
                    process.terminate()
                    return
        thread = threading.Thread(target=watchdog, daemon=True)
        thread.start()
        try:
            time.sleep(3)
            m = ViceMonitor(port=args.port, timeout=2)
            for game in ('snake','dreadline','ionrift','ironvein'):
                prg = args.build_root/game/(game+'.prg')
                if not reload_game(prg, port=args.port):
                    raise RuntimeError(f'{game}: reload failed')
                time.sleep(0.3)
                settings = m.command_sequence(['resourceget "Speed"','resourceget "AutostartWarp"','warp'])
                first = clock_sample(m)
                time.sleep(2)
                last = clock_sample(m)
                rate = (last['cycles']-first['cycles'])/(last['time']-first['time'])
                percent = 100*rate/985248
                shot = (args.out/(game+'-reload.png')).resolve()
                m.command(f'screenshot "{shot}" 2')
                result = {'game':game,'prg':str(prg),'bytes':prg.stat().st_size,
                          'settings':settings,'measured_speed_percent':round(percent,2),
                          'first':first,'last':last,'screenshot':str(shot),
                          'screenshot_created':shot.exists()}
                results['games'].append(result)
                print(json.dumps(result),flush=True)
                if not 85 <= percent <= 115:
                    raise RuntimeError(f'{game}: unexpected emulation speed {percent:.2f}%')
                if not re.search(r'\bSpeed=100\b',settings['resourceget "Speed"']):
                    raise RuntimeError('Speed resource not set to 100')
                if not re.search(r'\bAutostartWarp=0\b',settings['resourceget "AutostartWarp"']):
                    raise RuntimeError('AutostartWarp resource not disabled')
            # Check that exiting a paused capture context resumes cleanly.
            with ViceMonitor(port=args.port) as paused:
                paused.command('r',resume=False)
            results['after_paused_context'] = m.command('r')
            # A failed reload transaction should reset to a responsive machine.
            try:
                with ViceMonitor(port=args.port, reset_on_error=True) as faulty:
                    faulty.command('r',resume=False)
                    raise ValueError('intentional failed verification')
            except ValueError:
                pass
            time.sleep(0.3)
            results['after_error_cleanup'] = m.command('r')
        except Exception as error:
            results['failures'].append(str(error))
            print('LIVE CHECK FAILED:',error,flush=True)
        finally:
            stop.set()
            process.terminate()
            try: process.wait(timeout=3)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
            thread.join(timeout=1)
    text = logpath.read_text()
    results['network_errors'] = text.count('vice_network_send')
    results['log_bytes'] = logpath.stat().st_size
    if results['network_errors']:
        results['failures'].append('VICE network error loop detected')
    (args.out/'vice-smoke.json').write_text(json.dumps(results,indent=2)+'\n')
    return 1 if results['failures'] else 0


if __name__ == '__main__':
    raise SystemExit(main())

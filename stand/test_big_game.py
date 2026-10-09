"""Small R4 checks for sampling ABI, missing evidence and deterministic fixture generation."""
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_big_game as r4


class BigGameTests(unittest.TestCase):
    def test_experiment_registry_requires_matching_declared_hash(self):
        exp = json.loads((r4.ROOT/'stand/scenarios/tiny_map_move_turn.json').read_text())
        exp['environment']['mods_sha256'] = 'a'*64
        exp['environment']['dll_sha256'] = exp['environment']['db_sha256'] = exp['fixture']['sha256'] = 'a'*64
        with patch.object(r4.stand, 'read_experiment', return_value=exp), \
             patch.object(r4.stand.pins, 'read', return_value=None), \
             patch.object(r4.stand.os.path, 'isfile', return_value=True), \
             patch.object(r4.stand, 'sha256', return_value='a'*64):
            r4.stand.prepare_experiment(r4.stand.parse(['--experiment','unused','--mods','registry']))
            with self.assertRaisesRegex(r4.stand.Refused, 'supplied together'):
                r4.stand.prepare_experiment(r4.stand.parse(['--experiment','unused']))
            exp['environment']['mods_sha256'] = 'b'*64
            with self.assertRaisesRegex(r4.stand.Refused, 'mods: input SHA256'):
                r4.stand.prepare_experiment(r4.stand.parse(['--experiment','unused','--mods','registry']))
            del exp['environment']['mods_sha256']
            with self.assertRaisesRegex(r4.stand.Refused, 'supplied together'):
                r4.stand.prepare_experiment(r4.stand.parse(['--experiment','unused','--mods','registry']))

    @unittest.skipUnless(os.name == 'nt', 'Windows preflight')
    def test_wrong_architecture_refuses_before_preparing_a_run(self):
        with patch.object(r4, 'is_x64', return_value=True), self.assertRaisesRegex(ValueError, 'PE architecture'):
            r4.run(SimpleNamespace(host='unused', dll='unused', x86=True))

    @unittest.skipUnless(os.environ.get('CIV5_R4_NATIVE') == '1', 'explicit native journal check')
    def test_summary_preserves_calls_arguments_and_refusal(self):
        out = r4.ROOT/'host/out/x64-43'
        tc = Path(os.environ['CIV5_TOOLCHAIN'])
        vc = tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7'
        sdk = tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0'
        env = dict(os.environ, INCLUDE=str(sdk/'Include')+';'+str(vc/'include'))
        with tempfile.TemporaryDirectory(dir=r4.ROOT/'host/work/r4') as directory:
            work = Path(directory)
            source = work/'journal.cpp'
            source.write_text('#include "r1_journal.h"\nint main(){r1_call("engine.R4"); r1_call("engine.R4"); '
                              'r1_call("Database::R4"); r1_call("argument","[7]"); r1_unsupported("stop","[42]");}\n')
            build = json.loads((out/'build.json').read_text())
            command = next(c['argv'] for c in build['commands'] if c['name']=='r1_journal')
            command = [str(source) if arg.replace('\\','/').endswith('/host/r1_journal.cpp') else
                       '/Fo'+str(work/'journal.obj') if arg.startswith('/Fo') else arg for arg in command]
            subprocess.run(command,env=env,check=True,capture_output=True)
            subprocess.run([tc/'llvm19/bin/lld-link.exe','/MACHINE:x64','/SUBSYSTEM:CONSOLE',
                '/OUT:'+str(work/'journal.exe'), '/MANIFEST:EMBED','/MANIFESTINPUT:'+str(out/'host-amd64.manifest'),
                '/LIBPATH:'+str(vc/'lib/amd64'),'/LIBPATH:'+str(sdk/'Lib/x64'),
                'msvcrt.lib','msvcprt.lib','kernel32.lib',work/'journal.obj',out/'r1_journal.obj'],check=True,capture_output=True)
            for mode in ('0','1','2'):
                path = work/(mode+'.jsonl')
                run = subprocess.run([work/'journal.exe'], env=dict(env,CIV5_R1_JOURNAL=str(path),CIV5_R1_JOURNAL_SUMMARY=mode),capture_output=True)
                self.assertEqual(run.returncode,78)
                rows = [json.loads(line) for line in path.read_text().splitlines()]
                self.assertEqual(rows[-1],dict(event='unsupported',symbol='stop',args=[42]))
                self.assertEqual(rows[-2],dict(event='call',symbol='argument',args=[7]))
                if mode == '2':
                    self.assertEqual(rows[0]['args']['counts'],{'Database::R4':1,'engine.R4':2})
                    self.assertEqual(rows[0]['args']['calls'],3)
                    h=14695981039346656037
                    for name in ('engine.R4','engine.R4','Database::R4'):
                        for byte in name.encode()+b'\0': h=((h^byte)*1099511628211)&(2**64-1)
                    self.assertEqual(rows[0]['args']['ordered_fnv1a64'],f'{h:016x}')

    def test_missing_path_refuses(self):
        with self.assertRaises(ValueError):
            r4.semantic({'turn': 0})

    @unittest.skipUnless(os.name == 'nt', 'Win32 memory API')
    def test_native_memory_and_address_space(self):
        self.assertEqual(ctypes.sizeof(r4.Counters), 80)
        self.assertEqual(ctypes.sizeof(r4.Region), 48)
        before = r4.memory(-1, True)
        buffer = bytearray(16*1024*1024)
        after = r4.memory(-1)
        self.assertGreater(after['private_bytes'], before['private_bytes'] + 8*1024*1024)
        self.assertGreaterEqual(after['commit_peak'], after['private_bytes'])
        self.assertGreater(before['largest_free_block'], 0)
        self.assertEqual(len(buffer),16*1024*1024)
        cpu = r4.cpu_times(-1)
        self.assertGreater(cpu['system_total_s'], cpu['system_idle_s'])
        self.assertGreater(cpu['process_cpu_s'], 0)

    def test_fixture(self):
        db = os.environ.get('CIV5_R4_DB')
        if not db:
            self.skipTest('CIV5_R4_DB needed for pinned assembled DB')
        path = r4.ROOT/'host/fixtures/gen_big_map.py'
        spec = importlib.util.spec_from_file_location('gen_big_map',path)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        first = module.generate(db)
        self.assertEqual(first, module.generate(db))
        self.assertEqual(first, (path.parent/'big_43.lua').read_bytes())
        self.assertNotEqual(first,module.generate(db,module.SEED+1))
        self.assertLess(len(first),1024*1024)


if __name__ == '__main__':
    unittest.main()

import unittest
import hashlib
import json
from pathlib import Path
import tempfile

from a4_capture import png_bytes
from c3c_report import capture_observation, context_table, event_observation


class C3cReportTests(unittest.TestCase):
    def test_all_attempts_and_hidden_callback_failures_are_required(self):
        sources = [dict(context=str(i), completed=True) for i in range(45)]
        tree = [dict(instance=str(i), type='Context', initialized=True, hidden=True) for i in range(45)]
        calls = [dict(api='Lua.callback', context='2', completed=False)]
        missing = [dict(api='new-provider', context='3')]
        result = context_table(sources, tree, calls, missing)
        self.assertEqual(44, result['counts']['completed'])
        self.assertEqual('callback', result['contexts'][2]['failure_stage'])
        self.assertFalse(result['contexts'][3]['diagnostic_free'])
        with self.assertRaises(ValueError):
            context_table(sources[:-1], tree, calls, missing)

    def test_restore_requires_successful_handler_after_shown_return(self):
        show = dict(api='Lua.callback', context='FrontEnd/MainMenu', phase='show', args=[False, True],
                    completed=True, enter_sequence=2, exit_sequence=8)
        handler = dict(api='Lua.callback', context='FrontEnd/MainMenu', event='Events.SystemUpdateUI',
                       args=[6, 'MainMenu'], completed=True, enter_sequence=10, exit_sequence=14)
        effects = dict(events=[dict(stage='post', event='Events.SystemUpdateUI', args=[6, 'MainMenu'], sequence=7)])
        self.assertTrue(event_observation([show, handler], effects)['post_within_show_dispatch_after_return'])
        handler['enter_sequence'] = 6
        self.assertFalse(event_observation([show, handler], effects)['post_within_show_dispatch_after_return'])
        handler['completed'] = False
        self.assertFalse(event_observation([show, handler], effects)['shown_and_restore_completed'])

    def test_capture_spacing_and_hash_are_gates(self):
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory(dir=repo / 'client/out') as directory:
            out = Path(directory)
            data = png_bytes(1, 1, bytes([1, 2, 3]))
            digest = hashlib.sha256(data).hexdigest()
            frames = []
            for i in range(3):
                path = out / f'{i}.png'; path.write_bytes(data)
                frames.append(dict(file=str(path), sha256=digest, qpc_ticks=i*600, qpc_frequency=1000))
            baseline = dict(artifacts={'client/out/m1.png': dict(sha256=digest)})
            profile = out / 'm1-profile.json'
            profile.write_text(json.dumps(dict(capture_frames=frames)))
            self.assertEqual('STABLE', capture_observation(repo, out, baseline)['status'])
            frames[1]['qpc_ticks'] = 100
            profile.write_text(json.dumps(dict(capture_frames=frames)))
            self.assertEqual('NOT VERIFIED', capture_observation(repo, out, baseline)['status'])
            (out / '0.png').write_bytes(data + b'changed')
            with self.assertRaises(ValueError):
                capture_observation(repo, out, baseline)


if __name__ == '__main__':
    unittest.main()

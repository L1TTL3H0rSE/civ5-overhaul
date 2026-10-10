import unittest

from c3c_report import context_table, event_observation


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


if __name__ == '__main__':
    unittest.main()

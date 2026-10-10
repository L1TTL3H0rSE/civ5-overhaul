import tempfile
import unittest
from pathlib import Path

from measure import presents, PROVIDER
from build import OUT


class TraceTests(unittest.TestCase):
    def test_pid_and_event_filter_with_exact_utc_anchor(self):
        # The offset text is deliberately malformed in the same way as local tracerpt.
        def event(provider, event_id, pid, second, data=''):
            return f'''<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event">
              <System><Provider Guid="{provider}"/><EventID>{event_id}</EventID>
              <TimeCreated SystemTime="2026-10-10T15:24:{second}+02:59"/>
              <Execution ProcessID="{pid}"/></System><EventData>{data}</EventData></Event>'''
        header = event('trace-header', 0, 0, '43.674350100', '<Data Name="StartTime">134361086836743501</Data>')
        rows = header + event(PROVIDER, 43, 42, '44.674350100')
        rows += event(PROVIDER, 43, 99, '45.674350100')
        rows += event('another-provider', 43, 42, '46.674350100')
        rows += event(PROVIDER, 44, 42, '47.674350100')
        OUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUT) as directory:
            path = Path(directory) / 'trace.xml'
            path.write_text('<Events>' + rows + '</Events>')
            result = presents(path, 42)
        self.assertEqual(result, [dict(id=43, ticks=17916350846743501, data={})])


if __name__ == '__main__':
    unittest.main()

"""C5o: summarize one run's final C5b audit (path failures) and the listener refusals outside it.

python client/tools/c5o_audit.py RUN_OUT_DIR  -> JSON on stdout (bounded; no game files).
Each failure: context file, handler line, event/phase, the refused call's Lua line, diagnostic.
"""
import collections
import json
import re
from pathlib import Path
import sys


def where(call):
    diag = str(call.get('diagnostic') or '')
    m = re.search(r'([A-Za-z]+\.lua):(\d+):', diag)
    return dict(context=Path(str(call.get('context', ''))).name, handler_line=call.get('handler_line'),
                event=call.get('event') or call.get('phase') or call.get('control'),
                lua=m.group(1) + ':' + m.group(2) if m else None, diagnostic=diag[:300])


def summarize(out):
    run = json.loads((Path(out) / 'm3-ui-run.json').read_text())
    rows = [where(c) if isinstance(c, dict) else dict(diagnostic=c) for c in run.get('path_failures', [])]
    counts = collections.Counter((r.get('lua'), r.get('event'), (r.get('diagnostic') or '')[:120]) for r in rows)
    dim = collections.Counter()
    for row in run.get('t129_idle_dry_run', {}).get('resume_rows', []) or []:
        for listener in row.get('callbacks', []) if isinstance(row, dict) else []:
            if isinstance(listener, dict) and not listener.get('completed', True):
                dim[(row.get('lua_event'), Path(str(listener.get('context', ''))).name, str(listener.get('diagnostic'))[:120])] += 1
    return dict(status=run.get('status'), reason=run.get('reason'), actions=run.get('actions_completed'),
                path_failures=len(rows), by_site=[dict(lua=k[0], event=k[1], diagnostic=k[2], count=v) for k, v in counts.most_common()],
                resume_row_listener_failures=[dict(event=k[0], context=k[1], diagnostic=k[2], count=v) for k, v in dim.most_common()],
                ai_update_failures=len(run.get('ai_update_failures') or []), m4=run.get('m4'))


if __name__ == '__main__':
    print(json.dumps(summarize(sys.argv[1]), indent=1))

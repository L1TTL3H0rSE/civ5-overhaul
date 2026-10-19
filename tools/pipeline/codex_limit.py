"""codex_limit.py -> newest Codex rollout's last rate_limits: prints 'used_percent credits_balance file'."""
import glob, os, re
fs = sorted(glob.glob(os.path.expanduser('~/.codex/sessions/2026/10/*/*.jsonl')), key=os.path.getmtime)
last = None
for f in fs[-2:]:
    with open(f, encoding='utf-8', errors='ignore') as h:
        for line in h:
            if '"rate_limits"' in line:
                last = (f, line)
if last:
    m = re.search(r'"used_percent":([0-9.]+)', last[1]); b = re.search(r'"balance":"([0-9.]+)"', last[1])
    print(m.group(1) if m else '?', b.group(1)[:8] if b else '?', os.path.basename(last[0])[8:27])
else:
    print('? ? none')

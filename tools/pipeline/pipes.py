import os
names = os.listdir('\\\\.\\pipe\\')
print(len(names), 'pipes;', [p for p in names if any(k in p.lower() for k in ('codex', 'sky', 'cua', 'openai'))])

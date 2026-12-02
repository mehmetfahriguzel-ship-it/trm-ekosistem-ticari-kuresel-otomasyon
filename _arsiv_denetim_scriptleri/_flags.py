# -*- coding: utf-8 -*-
import re
txt = open('audit_report.txt', encoding='utf-8').read()
flags = txt.split('--- FLAGS ---')[1].split('--- FULL FILE LIST')[0]
for sec in ['BACKUP-LIKE', 'PY SYNTAX ERRORS', 'JSON PARSE ERRORS', 'EMPTY JSON']:
    m = re.search(re.escape(sec) + r'.*?(?=\n[A-Z][A-Z \-]+ \(|\Z)', flags, re.S)
    print('=' * 20, sec, '=' * 20)
    print((m.group(0) if m else 'none')[:9000])
print('=' * 20, 'TINY root-level html/py', '=' * 20)
for line in flags.splitlines():
    if re.match(r'\s+\d+\s+\S+\.(html|py)\s*$', line) and chr(92) not in line:
        print(line)

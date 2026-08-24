import re
import os

with open('baselines/baseline_v32.py', 'r') as f:
    sub = f.read()

parts = re.split(r'# ===================== (.*?\.py) =====================', sub)

for i in range(1, len(parts), 2):
    filename = parts[i]
    content = parts[i+1].strip() + '\n'
    
    if filename == 'agent.py' or not os.path.exists(filename):
        continue
        
    with open(filename, 'r') as f:
        lines = f.readlines()
        
    last_import = -1
    for idx, line in enumerate(lines):
        if line.startswith('import ') or line.startswith('from '):
            last_import = idx
            
    imports = ''.join(lines[:last_import+1])
    
    with open(filename, 'w') as out:
        out.write(imports + '\n\n' + content)
    print(f'Synced {filename}')


import json, subprocess, sys
from pathlib import Path

ROOT = Path(r'A:\PROYECTOS\OPENCODE\Reaper Manager')
CMD = ROOT / 'pieces' / 'el-jardin-del-viento' / 'out' / 'cmd'
log = []
for path in sorted(CMD.glob('*.json')):
    proc = subprocess.run(['node', str(ROOT / 'bin' / 'reaper-manager.js'), 'send', str(path), '--timeout', '180000'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    text = proc.stdout.strip()
    try:
        result = json.loads(text[text.index('{'):])
    except Exception:
        print(f'{path.name}: respuesta inválida\n{text}\n{proc.stderr}', flush=True)
        sys.exit(2)
    ok = proc.returncode == 0 and result.get('ok') is True
    data = result.get('data', {})
    row = {'file': path.name, 'ok': ok, 'id': result.get('id'), 'items': data.get('items'), 'notes': data.get('notes'), 'error': result.get('error')}
    log.append(row)
    print(f'{path.stem}: {"OK" if ok else "ERROR"} items={data.get("items")} notes={data.get("notes")}', flush=True)
    if not ok:
        print(text, proc.stderr, flush=True)
        break
(ROOT / 'pieces' / 'el-jardin-del-viento' / 'out' / 'load-report.json').write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding='utf-8')
if not log or any(not x['ok'] for x in log):
    sys.exit(1)
print(f'Cargadas {len(log)} pistas sin errores.')

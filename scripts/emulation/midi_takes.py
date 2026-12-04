"""MIDI versions as takes of one item on one track (user, 25 nov 2026: "lo que tendrás que hacer serán nuevas
versiones de MIDI... no tiene sentido tener dos pistas con exactamente el mismo instrumento cargado"). A new track
only for another instrument or another kind of Kontakt instrument; a new MIDI version is a new take, named after the
version, and becomes the active take (REAPER plays only the active take: ALLTAKES 0).

Works through the bridge's item_chunk_dump / item_chunk_set (item 0 of the track, found by exact name), so it needs
no bridge change and no selection. replace_midi deletes every MIDI item of a track, takes included: never use it on
a track that holds versions.

usage:
  midi_takes.py list TRACK
  midi_takes.py add TRACK VERSION REPLACE_OR_ITEM.json [--keep-active] [--replace]   # new take from a generator's JSON
                                                     # (--replace: overwrite the take of that name, for iterations)
  midi_takes.py activate TRACK VERSION                                   # play this version
  midi_takes.py merge TRACK SRC_TRACK=VERSION [...] [--name-current V] [--active V]
       # copy item 0 of each SRC_TRACK in as a take named VERSION (the source tracks are left alone; delete them
       # afterwards by exact name if they are discarded)
  midi_takes.py remove TRACK VERSION                                     # delete one take (lab takes)
  midi_takes.py rename TRACK OLD NEW
REPLACE_OR_ITEM.json: {"type":"replace_midi","midi":[item]} as written by the generators, or {"midi":[item]}, or the
item itself ({"notes","cc",...}). Only the first MIDI item is used.
"""
import sys, os, json, re, uuid, argparse, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix='midi_takes_')
TMP_TRACK = '_midi_takes_tmp'


def send(cmd):
    p = os.path.join(TMP, 'cmd.json')
    json.dump(cmd, open(p, 'w'))
    r = subprocess.run(['node', os.path.join(ROOT, 'bin', 'reaper-manager.js'), 'send', p], capture_output=True,
                       text=True, cwd=ROOT)
    txt = r.stdout.strip()
    try:
        res = json.loads(txt[txt.index('{'):])
    except ValueError:
        raise SystemExit(f'bridge gave no JSON for {cmd["type"]}: {txt[-400:]} {r.stderr[-400:]}')
    if not res.get('ok', False):
        raise SystemExit(f'{cmd["type"]} failed: {json.dumps(res)[:600]}')
    return res


def dump(track, index=0):
    out = os.path.join(TMP, f'dump_{abs(hash(track))}.txt').replace('\\', '/')
    send({'type': 'item_chunk_dump', 'track': track, 'index': index, 'out': out})
    return open(out, encoding='utf-8', errors='surrogateescape').read()


def setchunk(track, chunk, index=0):
    p = os.path.join(TMP, 'set.txt').replace('\\', '/')
    open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='\n').write(chunk)
    return send({'type': 'item_chunk_set', 'track': track, 'index': index, 'file': p})


def parse(chunk):
    """-> header lines, [ {'lines': [...], 'sel': bool} ]  (take lines without the TAKE marker)"""
    lines = chunk.strip('\n').split('\n')
    assert lines[0].strip().startswith('<ITEM') and lines[-1].strip() == '>', 'not an item chunk'
    inner = lines[1:-1]
    depth = 0; first_name = None; marks = []
    for i, ln in enumerate(inner):
        s = ln.strip()
        if depth == 0:
            if first_name is None and s.startswith('NAME '):
                first_name = i
            if s == 'TAKE' or s.startswith('TAKE '):
                marks.append(i)
        if s.startswith('<'):
            depth += 1
        elif s == '>':
            depth -= 1
    assert first_name is not None, 'item has no take'
    header = inner[:first_name]
    bounds = [first_name] + marks + [len(inner)]
    takes = []
    for j in range(len(bounds) - 1):
        a, b = bounds[j], bounds[j + 1]
        if j == 0:
            takes.append({'lines': inner[a:b], 'sel': False})
        else:
            mark = inner[a].strip().split()
            takes.append({'lines': inner[a + 1:b], 'sel': 'SEL' in mark[1:]})
    if not any(t['sel'] for t in takes):
        takes[0]['sel'] = True
    return header, takes


def build(header, takes):
    out = ['<ITEM'] + header
    for j, t in enumerate(takes):
        if j > 0:
            out.append('TAKE SEL' if t['sel'] else 'TAKE')
        out += t['lines']
    out.append('>')
    return '\n'.join(out) + '\n'


def take_name(t):
    for ln in t['lines']:
        s = ln.strip()
        if s.startswith('NAME '):
            return s[5:].strip().strip('"')
    return ''


def set_name(t, name):
    for k, ln in enumerate(t['lines']):
        if ln.strip().startswith('NAME '):
            t['lines'][k] = 'NAME "' + name.replace('"', "'") + '"'
            return


def new_guids(t):
    """fresh take / source / pool GUIDs, so a copied take is never pooled with its origin"""
    g = lambda: '{' + str(uuid.uuid4()).upper() + '}'
    t['lines'] = [re.sub(r'^(\s*(?:GUID|POOLEDEVTS)\s+)\{[0-9A-Fa-f-]+\}', lambda m: m.group(1) + g(), ln) for ln in t['lines']]


def header_set(header, key, value):
    for k, ln in enumerate(header):
        if ln.strip().startswith(key + ' '):
            header[k] = f'{key} {value}'
            return
    header.append(f'{key} {value}')


def header_get(header, key):
    for ln in header:
        if ln.strip().startswith(key + ' '):
            return ln.strip().split()[1]
    return None


def activate(takes, version):
    names = [take_name(t) for t in takes]
    if version not in names:
        raise SystemExit(f'no take named {version!r}: {names}')
    for t in takes:
        t['sel'] = take_name(t) == version


def merge_in(track, sources, name_current=None, active=None, replace=False):
    header, takes = parse(dump(track))
    if name_current:
        set_name([t for t in takes if t['sel']][0], name_current)
    length = float(header_get(header, 'LENGTH') or 0)
    for src_track, version in sources:
        h2, t2 = parse(dump(src_track))
        if float(header_get(h2, 'POSITION') or 0) != float(header_get(header, 'POSITION') or 0):
            raise SystemExit(f'{src_track}: item position differs from {track}; not merged')
        length = max(length, float(header_get(h2, 'LENGTH') or 0))
        src = [t for t in t2 if t['sel']][0]
        src = {'lines': list(src['lines']), 'sel': False}
        set_name(src, version); new_guids(src)
        existing = [take_name(t) for t in takes]
        if version in existing and replace:
            takes = [t for t in takes if take_name(t) != version]
        elif version in existing:
            raise SystemExit(f'{track} already has a take named {version!r}')
        takes.append(src)
    header_set(header, 'LENGTH', f'{length:g}')
    header_set(header, 'ALLTAKES', '0')
    activate(takes, active or take_name([t for t in takes if t['sel']][0]))
    return setchunk(track, build(header, takes))


def load_item(path):
    d = json.load(open(path))
    if isinstance(d, dict) and 'midi' in d:
        return d['midi'][0]
    if isinstance(d, dict) and 'item' in d and 'notes' in d['item']:
        return d['item']
    if isinstance(d, dict) and 'notes' in d:
        return d
    raise SystemExit(f'{path}: no MIDI item found')


def add(track, version, path, keep_active=False, replace=False):
    item = dict(load_item(path)); item['name'] = version
    send({'type': 'create_tracks', 'count': 1, 'name': TMP_TRACK})
    try:
        send({'type': 'add_midi', 'track': TMP_TRACK, 'midi': [item]})
        header, takes = parse(dump(track))
        current = take_name([t for t in takes if t['sel']][0])
        if keep_active and replace and current == version:
            keep_active = False
        res = merge_in(track, [(TMP_TRACK, version)], active=current if keep_active else version, replace=replace)
    finally:
        send({'type': 'delete_tracks', 'filter': {'type': 'name_equals', 'value': TMP_TRACK}})
    return res


def show(track):
    header, takes = parse(dump(track))
    for j, t in enumerate(takes):
        print(f"  {j}: {take_name(t)}{'  <- activa' if t['sel'] else ''}")


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest='cmd', required=True)
s = sub.add_parser('list'); s.add_argument('track')
s = sub.add_parser('add'); s.add_argument('track'); s.add_argument('version'); s.add_argument('json'); s.add_argument('--keep-active', action='store_true')
s.add_argument('--replace', action='store_true', help='overwrite the take with this name (iterating one version)')
s = sub.add_parser('activate'); s.add_argument('track'); s.add_argument('version')
s = sub.add_parser('merge'); s.add_argument('track'); s.add_argument('sources', nargs='+'); s.add_argument('--name-current'); s.add_argument('--active')
s = sub.add_parser('remove'); s.add_argument('track'); s.add_argument('version')
s = sub.add_parser('rename'); s.add_argument('track'); s.add_argument('old'); s.add_argument('new')
a = ap.parse_args()

if a.cmd == 'list':
    print(a.track); show(a.track)
elif a.cmd == 'add':
    add(a.track, a.version, a.json, a.keep_active, a.replace); print(a.track); show(a.track)
elif a.cmd == 'activate':
    header, takes = parse(dump(a.track)); activate(takes, a.version); setchunk(a.track, build(header, takes)); show(a.track)
elif a.cmd == 'merge':
    srcs = [tuple(x.split('=', 1)) for x in a.sources]
    merge_in(a.track, srcs, a.name_current, a.active); print(a.track); show(a.track)
elif a.cmd == 'remove':
    header, takes = parse(dump(a.track))
    keep = [t for t in takes if take_name(t) != a.version]
    if len(keep) == len(takes) or not keep:
        raise SystemExit(f'no take {a.version!r} (or it is the only one)')
    if not any(t['sel'] for t in keep):
        keep[-1]['sel'] = True
    setchunk(a.track, build(header, keep)); show(a.track)
elif a.cmd == 'rename':
    header, takes = parse(dump(a.track))
    hit = [t for t in takes if take_name(t) == a.old]
    if not hit:
        raise SystemExit(f'no take {a.old!r}')
    set_name(hit[0], a.new); setchunk(a.track, build(header, takes)); show(a.track)

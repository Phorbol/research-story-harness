"""Build review drafts from ordered comparisons, then revise by section deltas."""
from copy import deepcopy
from pathlib import Path
import json
import re
import shutil

from .contracts import ContractError, read_json
from .reading import read_path
from .runtime import Project


def require_text(row, *keys):
    for k in keys:
        if not isinstance(row.get(k), str) or not row[k].strip():
            raise ContractError('Missing nonempty field: ' + k)


def expectations(row):
    """Author-written conditional sentences, used verbatim before the observation."""
    options = row.get('expectations', [])
    if 'expectations' in row and (
        not isinstance(options, list) or
        any(not isinstance(t, str) or not t.strip() for t in options) or
        len({t.strip() for t in options}) < 2
    ):
        raise ContractError('Supply distinct predictions or omit expectations for descriptive sections')
    return options


def opening(row):
    return row['why'] + ''.join(expectations(row)) + row['comparison']


def arrange(spec):
    """Walk back from the paper's final question. Keep a shared comparison only once."""
    rows = spec['sections']
    if 'destination' not in spec:
        if any('open_question' in row for row in rows):
            raise ContractError('Use a whole-paper draft to carry an open question')
        if any('requires' in row for row in rows):
            raise ContractError('Set destination to order the comparisons')
        return rows
    by_id = {row['id']: row for row in rows}
    if len(by_id) != len(rows):
        raise ContractError('Duplicate section')
    ordered, active, seen = [], set(), set()

    def include(key):
        if key not in by_id or key in active:
            raise ContractError('Missing or cyclic comparison: ' + str(key))
        if key in seen:
            return
        active.add(key)
        parents = by_id[key].get('requires', [])
        if not isinstance(parents, list) or any(not isinstance(p, str) for p in parents):
            raise ContractError('Expected a list of section IDs for ' + key)
        for parent in parents:
            include(parent)
        active.remove(key)
        seen.add(key)
        ordered.append(by_id[key])

    include(spec['destination'])
    unused = set(by_id) - seen
    if unused:
        raise ContractError('Unplaced sections (keep contrary evidence with its claim): ' +
                            ', '.join(sorted(unused)))
    return ordered


def closing(row):
    """Keep the boundary attached to the interpretation, never as a new observation."""
    require_text(row, 'finding')
    if 'open_question' in row:
        require_text(row, 'open_question')
    return row['finding'] + row.get('open_question', '')


def align(row):
    """Transpose comparisons into paragraphs by unit, keeping unmatched observations."""
    if 'series' not in row:
        return [], []
    series = row['series']
    if not isinstance(series, dict) or len(series) < 2:
        raise ContractError('Expected two or more series')
    units = {}
    for name, column in series.items():
        if not name.strip() or not isinstance(column, dict):
            raise ContractError('Expected named series of observations')
        for key, value in column.items():
            if not key.strip() or not isinstance(value, str) or not value.strip():
                raise ContractError('Omit missing observations instead of supplying empty prose')
            units.setdefault(key, {})[name] = value
    if not units:
        raise ContractError('No observations in series')
    paired, partial, gaps = [], [], []
    for key, cells in units.items():
        missing = [name for name in series if name not in cells]
        if missing:
            gaps.append(f"{key} 缺 " + "、".join(missing))
        (partial if missing else paired).append(''.join(cells.values()))
    return paired + partial, gaps


def rehearse_route(source, omit=None, through=None, spine=False):
    """Read the short manuscript before expanding it. Omission never mutates a draft."""
    spec = read_json(source)
    rows = arrange(spec)
    ids = {r['id'] for r in rows}
    if ('destination' not in spec or any(x is not None and x not in ids for x in (omit, through))
            or (omit is not None and through == omit)):
        raise ContractError('A destination and valid section selection are required')
    passages, notes = [], []
    for row in rows:
        if row['id'] == omit:
            continue
        require_text(row, 'why', 'comparison', 'finding')
        aligned, missing = align(row)
        if not spine or not passages:
            passages.append(opening(row))
        if not spine:
            passages.extend(aligned)
        elif 'series' in row:
            notes.extend([row['id'] + ' · 同对象对读', *aligned])
            notes.extend('本稿未列 · ' + m for m in missing)
        passages.extend([*(e['text'] for e in row['exceptions']), closing(row)])
        if row['id'] == through:
            break
    if notes:
        passages.extend(['---', *notes])
    return '\n\n'.join(passages)


def rehearse(source, key, premises=False):
    """Stop at the live comparison. Hide the title, result, figure and later text."""
    prior = []
    spec = read_json(source)
    rows = arrange(spec)
    if premises:
        # A parallel question may depend on an earlier result, not its predecessor.
        # Allow an empty motivation on the first pass, before the author chooses one.
        by_id = {r['id']: r for r in rows}
        target = by_id.get(key)
        if not target or not target.get('requires'):
            raise ContractError('Choose a section with direct comparisons')
        for parent in target['requires']:
            r = by_id[parent]
            prior.extend([*(e['text'] for e in r['exceptions']), closing(r)])
        require_text(target, 'comparison')
        return '\n\n'.join(prior + [opening(dict(target, why=target.get('why', '')))])
    for row in rows:
        if row['id'] == key:
            require_text(row, 'why', 'comparison')
            return '\n\n'.join(prior + [opening(row)])
        if 'destination' in spec or expectations(row):
            prior = [closing(row)]
        else:
            prior = [row['body'], *(e['text'] for e in row['exceptions'])]
    raise ContractError('Unknown section: ' + key)


def prepare(source):
    """Allocate actual writing slots from evidence before prose is supplied."""
    spec = read_json(source)
    require_text(spec, 'author', 'story', 'scope', 'paper', 'citation')
    seen = set()
    for section in spec['sections']:
        require_text(section, 'id', 'question', 'comparison', 'locator')
        if expectations(section):
            section.setdefault('finding', '')
        else:
            require_text(section, 'finding')
        key = section['id']
        if key in seen or not re.fullmatch('[A-Za-z][A-Za-z0-9_]*', key):
            raise ContractError('Invalid or duplicate section: ' + key)
        seen.add(key)
        for item in section['exceptions']:
            require_text(item, 'text', 'locator')
        for field in ('title', 'why', 'body', 'caption', 'image'):
            section.setdefault(field, '')
    if not seen:
        raise ContractError('No sections')
    spec['sections'] = arrange(spec)
    spec['paper'] = str((Path(source).resolve().parent / spec['paper']).resolve())
    return spec


def revise(parent, edits):
    """Re-use the previously bound comparison and exception sentences by default."""
    spec = deepcopy(parent)
    rows = {s['id']: s for s in spec['sections']}
    changes = []
    for key, patch in edits.items():
        if key not in rows or not patch:
            raise ContractError('Unknown or empty section edit: ' + key)
        extra = set(patch) - {'title','why','body','caption','image','question','comparison',
                              'finding','locator','expectations','open_question','series','append_exceptions','correct','reason'}
        if extra:
            raise ContractError('Not a draft slot: ' + ', '.join(sorted(extra)))
        require_text(patch, 'reason')
        old = deepcopy(rows[key])
        row = rows[key]
        for field, value in patch.items():
            if field == 'correct':
                for change in value:
                    require_text(change, 'before', 'text', 'locator', 'reason')
                    matches = [x for x in row['exceptions'] if x['text'] == change['before']]
                    if len(matches) != 1:
                        raise ContractError('Correction does not identify one prior exception')
                    matches[0].update(text=change['text'], locator=change['locator'])
            elif field == 'append_exceptions':
                row['exceptions'].extend(value)
            elif field == 'series':
                if not isinstance(value, dict):
                    raise ContractError('Expected series edits by experiment')
                for name, cells in value.items():
                    if not isinstance(cells, dict):
                        raise ContractError('Expected observations by comparison unit')
                    row.setdefault('series', {}).setdefault(name, {}).update(cells)
            elif field != 'reason':
                row[field] = value
        changes.append(dict(section=key, reason=patch['reason'], before=old, after=row,
                            corrections=patch.get('correct', [])))
    return spec, changes


def compose(project, source, previous=None):
    root = project.root
    if root.exists() and any(root.iterdir()):
        raise ContractError('Choose a new empty project for the draft')
    source = Path(source).resolve()
    changes = []
    if previous:
        old = Project(previous)
        saved = old.load()
        parent = saved.get('composition')
        if not parent or any(e['revision'] > parent['revision'] and e['action'] in ('put','accept','restore_prose') for e in saved['events']):
            raise ContractError('Prior draft must be an unchanged composition checkpoint')
        if read_path(saved, old.root, 'Reading', 'prose').strip() != (old.root/'Results.md').read_text(encoding='utf-8').strip():
            raise ContractError('Prior Results changed outside the composition')
        if old.status()['changed_source_files']:
            raise ContractError('Prior source changed')
        spec, changes = revise(parent['spec'], read_json(source))
    else:
        spec = prepare(source)
    sections = spec['sections']
    for row in sections:
        require_text(row, 'title','why','comparison','question','finding','locator')
        if 'series' in row:
            if 'destination' not in spec or not isinstance(row.get('body'), str):
                raise ContractError('Use series in a whole-paper draft with a text body')
            align(row)
        else:
            require_text(row, 'body')
        expectations(row)
        if 'open_question' in row:
            if 'destination' not in spec:
                raise ContractError('Use a whole-paper draft to carry an open question')
            require_text(row, 'open_question')
        if row.get('image'):
            require_text(row, 'caption')
            row['image'] = str((source.parent / row['image']).resolve())
        elif row.get('caption'):
            raise ContractError('Caption without image')
        for e in row['exceptions']:
            require_text(e, 'text', 'locator')
    project.init()

    def bind(path, key, dest, title):
        path = Path(path)
        target = root / dest
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(path, target)
        project.put('source', dict(id=key, title=title, locator=spec['citation'],
            purposes=['scientific_evidence'], identity_status='unconfirmed',
            extraction_status='unchecked', artifact=dest, bibliography={},
            retrieved_at=spec.get('retrieved_at','not recorded'), coverage=spec['scope']))
        return str(target)

    spec['paper'] = bind(spec['paper'], 'Paper', 'source' + Path(spec['paper']).suffix, spec['citation'])
    paragraphs, units, claims = [], [], []
    observations = {}
    for i,row in enumerate(sections, 1):
        k = row['id']
        cid, uid = 'C_' + k, 'U_' + k
        ids = ['Paper']
        # Each incoming comparison sits next to its own result, never on the previous experiment.
        predictions = expectations(row)
        aligned, _ = align(row)
        prose = '\n\n'.join(x for x in [row['body'], *aligned] if x)
        parts = ['## ' + row['title'], opening(row), prose]
        if row.get('image'):
            ext = Path(row['image']).suffix.lower()
            if ext not in ('.png','.jpg','.jpeg'):
                raise ContractError('Use a PNG or JPEG figure')
            path = f'figures/F{i}' + ext
            row['image'] = bind(row['image'], 'Fig_' + k, path, row['title'])
            ids.append('Fig_' + k)
        evidence = []
        # In a contrast the observation is evidence, the finding is its interpretation.
        explicit_end = 'destination' in spec or bool(predictions)
        observation = prose if explicit_end else row['finding']
        for j,item in enumerate([dict(text=observation, locator=row['locator'])] + row['exceptions']):
            eid = f'E_{k}_{j}'
            project.put('evidence', dict(id=eid, source_ids=ids if not j else ['Paper'],
                        locator=item['locator'], observation=item['text']))
            evidence.append(eid)
            if j:
                parts.append(item['text'])
        if row.get('image'):
            parts += [f'![图 {i}]({path})', row['caption']]
        if explicit_end:
            parts.append(closing(row))
        # Bring the actual observations and their counterexamples into the later
        # claim's review context, even across intervening comparisons.
        observations[k] = evidence.copy()
        for parent_id in row.get('requires', []):
            evidence.extend(observations[parent_id])
        evidence = list(dict.fromkeys(evidence))
        project.put('claim', dict(id=cid, statement=closing(row), evidence_ids=evidence,
            scope=dict(systems=[k], conditions=[row['comparison']], population=spec['scope']),
            warrant=''.join(predictions) or row['comparison'], assumptions=[], alternatives=predictions + [x['text'] for x in row['exceptions']],
            assertions=[], importance='key'))
        claims.append(cid)
        links = dict(claim_ids=[cid], evidence_ids=evidence)
        paragraphs.append(dict(unit_id=uid, reader_question=row['question'], next_understanding=closing(row),
            reading=dict(title=row['title'], needs=row.get('needs',[]), adds=row.get('adds',[]),
                         bridge=parts[1], panel_ids=row.get('panel_ids',[])), **links))
        units.append(dict(id=uid, text='\n\n'.join(parts), kind='results',
                          citation_ids=ids, plan_ids=['Reading'], assertions=[], **links))
    gaps = list(dict.fromkeys(spec.get('gaps', []) + [
        r['open_question'] for r in sections if 'open_question' in r]))
    project.put('plan', dict(id='Reading', claim_ids=claims, source_ids=['Paper'], context_ids=[],
        stories=[dict(story=spec['story'], claim_ids=claims, supported_boundary=spec['scope'], gaps=gaps)],
        selected_story=0, paragraphs=paragraphs, assumed=spec.get('assumed',[])))
    for unit in units:
        project.put('unit',unit)
    with project.locked():
        state = project.load()
        state['composition'] = dict(spec=spec, revision=state['revision']+1, changes=changes)
        project._save(state, dict(action='compose', previous=str(previous or '')))
    (root/'sections').mkdir()
    for i,u in enumerate(units,1):
        (root/f'sections/{i:02}.md').write_text(u['text'].replace('](figures/','](../figures/')+'\n',encoding='utf-8')
    (root/'Results.md').write_text(read_path(state,root,'Reading','prose')+'\n',encoding='utf-8')
    (root/'changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
    return dict(draft=str(root/'Results.md'), sections=len(units), carried_exceptions=sum(
        len(r['exceptions']) for r in sections), review='unassessed')

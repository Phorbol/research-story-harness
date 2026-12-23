"""Read a selected plan in order. Only explicitly declared concepts are tracked."""
from .contracts import ContractError
from .verify import closure, stale_bindings


def sequence(state, plan_id, through=None, omit=None):
    plan = state['entities']['plan'].get(plan_id)
    if plan is None:
        raise ContractError('Unknown plan: ' + plan_id)
    rows = plan['paragraphs']
    ids = [p['unit_id'] for p in rows]
    if len(set(ids)) != len(ids):
        raise ContractError('Reading order needs one entry per unit ID')
    for key in (through, omit):
        if key is not None and key not in ids:
            raise ContractError('Unknown unit in plan: ' + key)
    if through:
        rows = rows[:ids.index(through) + 1]
    if omit:
        rows = [p for p in rows if p['unit_id'] != omit]
    if not rows:
        raise ContractError('No reading units selected')
    return plan, rows


def bound_units(state, plan_id, rows):
    ordered = {}
    for row in rows:
        key = row['unit_id']
        unit = state['entities']['unit'].get(key)
        if not unit or plan_id not in unit['plan_ids']:
            raise ContractError('Missing prose or plan link: ' + key)
        for field in ('claim_ids', 'evidence_ids'):
            if not set(row[field]) <= set(unit[field]):
                raise ContractError(key + ': prose missing planned ' + field)
        ordered[key] = unit
    return ordered


def read_path(state, root, plan_id, view, through=None, omit=None):
    plan, rows = sequence(state, plan_id, through, omit)
    if view == 'prose':
        units = bound_units(state, plan_id, rows)
        return '\n\n'.join(u['text'] for u in units.values())
    if view == 'titles':
        titles = [p.get('reading', {}).get('title') for p in rows]
        if not any(titles):
            raise ContractError('No planned titles in selection')
        return '\n\n'.join(t for t in titles if t)

    known = set(plan.get('assumed', []))
    selected = plan['stories'][plan['selected_story']]
    steps, gaps, untracked = [], [], []
    stale = set(stale_bindings(state, root))
    for i, row in enumerate(rows):
        key = row['unit_id']
        reading = row.get('reading', {})
        if not reading:
            untracked.append(key)
        missing = [x for x in reading.get('needs', []) if x not in known]
        for concept in missing:
            later = next((p['unit_id'] for p in rows[i + 1:]
                          if concept in p.get('reading', {}).get('adds', [])), None)
            gaps.append(dict(unit=key, needs=concept, later=later))
        deps = closure(state, row['claim_ids'])
        text = state['entities']['unit'].get(key, {}).get('text')
        bridge = reading.get('bridge')
        steps.append({**row, 'bridge_verbatim': bridge in text if bridge and text else None, 'missing_at_entry': missing,
                      'outside_selected_story': sorted(set(row['claim_ids']) - set(selected['claim_ids'])),
                      'evidence_outside_local_claims': sorted(set(row['evidence_ids']) - set(deps)),
                      'locators': {e: state['entities']['evidence'][e]['locator'] for e in row['evidence_ids']},
                      'next_question': rows[i + 1]['reader_question'] if i + 1 < len(rows) else None})
        if not missing:
            known.update(reading.get('adds', []))
    relevant = [plan_id] + [p['unit_id'] for p in rows if p['unit_id'] in state['entities']['unit']]
    return dict(story=selected, assumed=plan.get('assumed', []), steps=steps,
                gaps=gaps, untracked=untracked, stale=sorted(stale.intersection(closure(state, relevant))),
                limits='Declared prerequisites only. Unmet steps do not supply their additions. No semantic review.')

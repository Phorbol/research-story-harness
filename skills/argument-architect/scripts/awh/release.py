"""Separate manuscript-level decisions from author attestations. No identity authentication."""
from .contracts import ContractError, canonical
from .reading import sequence, bound_units
from .verify import text_digest


def packet(state, order_plan=None):
    entities = state['entities']
    units = entities['unit']
    if order_plan:
        _, rows = sequence(state, order_plan)
        ordered = bound_units(state, order_plan, rows)
        if set(ordered) != set(units):
            raise ContractError('Review must cover the full manuscript')
        units = ordered
    if not units:
        raise ContractError('No prose')
    content = dict(order_plan=order_plan, order=list(units), entities=entities,
                   composition=state.get('composition'), revision=state['revision'])
    return dict(snapshot=text_digest(canonical(content)), order_plan=order_plan,
                units=[dict(id=k,text=u['text'],evidence_ids=u['evidence_ids']) for k,u in units.items()],
                changes=state.get('composition',{}).get('changes',[]))


def record(project, review):
    with project.locked():
        state = project.load()
        project._active(state)
        expected = packet(state, review.get('order_plan'))
        if review.get('snapshot') != expected['snapshot']:
            raise ContractError('Review is for another manuscript snapshot')
        prior = {r['reviewer'] for group in ('assessments','unit_reviews') for r in state[group].values()}
        prior.add(state.get('composition',{}).get('spec',{}).get('author',''))
        person = review['reviewer'].strip()
        if not person or person.casefold() in {p.strip().casefold() for p in prior}:
            raise ContractError('A separate reader must supply the release decision')
        if review.get('role') != 'independent_reader' or review.get('decision') not in ('revise','approve'):
            raise ContractError('Expected independent_reader decision')
        for k in ('retelling','transitions','counterevidence','sources'):
            if not isinstance(review.get(k),str) or review[k].strip().casefold() in ('','pass','ok'):
                raise ContractError('Supply the reader observation for ' + k)
        state['release_review'] = dict(review=review, revision=state['revision']+1)
        project._save(state, dict(action='record_decision', reviewer=person, decision=review['decision']))
        return dict(revision=state['revision'], decision=review['decision'], identity='declared only')

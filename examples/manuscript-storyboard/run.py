"""Rehearse two orders of the same source-linked Results excerpt (standard library)."""
import csv
from decimal import Decimal
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'skills/argument-architect/scripts'))
from awh.runtime import Project
from awh.reading import read_path


def build(root):
    root = Path(root)
    project = Project(root)
    project.init()
    src = root / 'edges.csv'
    with (HERE.parent / 'source-bound-publication/jpcl.csv').open('rb') as f, src.open('xb') as out:
        shutil.copyfileobj(f, out)
    with src.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    # Recompute widths from the rounded endpoints. Keep the two MnClI prototypes distinct.
    widths = {r['id']: Decimal(r['cbm']) - Decimal(r['vbm']) for r in rows}
    window = {k for k, v in widths.items() if Decimal('1.23') <= v <= 3}
    aligned = {r['id'] for r in rows if Decimal(r['vbm']) < Decimal('-5.67')
               and Decimal(r['cbm']) > Decimal('-4.44')}
    both = window & aligned
    if (len(rows), len(widths), window, set(widths) - aligned, both) != (
            11, 11, {'1628', '1781', '3126'}, {'1628', '3126'}, {'1781'}):
        raise ValueError('Source partition changed. Reconsider the worked prose.')
    project.put('source', dict(id='Paper', title='ML-Aided Computational Screening of 2D Materials for Photocatalytic Water Splitting',
        locator='https://doi.org/10.1021/acs.jpclett.4c00425', purposes=['scientific_evidence'],
        identity_status='confirmed', extraction_status='checked', artifact='edges.csv',
        bibliography={'authors': 'Wang et al.', 'year': '2024'}, retrieved_at='2026-12-20',
        coverage='Local Table 1 endpoint transcription. Criteria from accepted manuscript p. 5. No experimental activity data.'))
    steps = [
        ('Width', '哪些候选的带隙在窗口内？', '11 个候选中有 3 个符合带隙窗口',
         ['带隙'], ['窗口内的三个候选'], ['A'], '带隙给出两条带边的间距，却没有告诉我们它们相对水的氧化还原电位在哪里。',
         '筛选光解水材料时，只看带隙能把候选范围缩小到什么程度？Wang 等在稳定性筛选后保留了 11 个二维结构。我们用其表 1 中保留两位小数的 G₀W₀ 带边估计值复算带隙，沿用初筛的 1.23–3.00 eV 窗口，得到 SnSSe、TiFCl 和 WTeO 三个候选。'),
        ('Position', '这三个候选的带边位置也合适吗？', '两个候选的导带底低于还原阈值',
         ['窗口内的三个候选'], ['位置条件及两项例外'], ['B'], '恰好，未跨过还原阈值的两个结构都在带隙筛选留下的三个候选之中。',
         '在 pH = 0、以真空能级为零点时，价带顶须低于 −5.67 eV，导带底须高于 −4.44 eV。11 个结构的价带顶均满足条件。SnSSe 和 WTeO 的导带底分别为 −4.61 和 −5.11 eV，其余 9 个结构满足两项带边条件。'),
        ('Intersection', '两项筛选合起来留下什么？', '仅 TiFCl 同时符合窗口与带边条件',
         ['位置条件及两项例外', '窗口内的三个候选'], ['联合筛选范围'], ['A', 'B'], '',
         '两组候选的交集只剩 TiFCl。其价带顶和导带底分别为 −5.82 和 −3.70 eV，带隙为 2.12 eV。这组计算结果支持优先验证 TiFCl。实际分解水活性仍需独立检验。')]
    paragraphs, units = [], {}
    for name, question, title, needs, adds, panels, bridge, body in steps:
        c, e = 'C' + name, 'E' + name
        project.put('evidence', dict(id=e, source_ids=['Paper'],
            locator='Accepted manuscript pp. 5, 12–14, Table 1. Reanalysis in run.py / ' + name,
            observation=body))
        project.put('claim', dict(id=c, statement=title, evidence_ids=[e], importance='key',
            scope=dict(systems=['2D structures'], conditions=['pH 0', 'G₀W₀ edges with HSE06 band-gap centers'],
                       population='11 Table 1 structure IDs'), warrant='Reapply specified cutoffs per structure ID',
            assumptions=['Rounded tabulated endpoints'], alternatives=['Different screening criteria'], assertions=[]))
        reading = dict(title=title, needs=needs, adds=adds, panel_ids=panels)
        if bridge:
            reading['bridge'] = bridge
        paragraphs.append(dict(unit_id=name, claim_ids=[c], evidence_ids=[e], reader_question=question,
                               next_understanding=title, reading=reading))
        units[name] = dict(id=name, kind='results', text=body + bridge, claim_ids=[c], evidence_ids=[e],
                           citation_ids=['Paper'], plan_ids=['Reading'], assertions=[])
    claims = [u['claim_ids'][0] for u in units.values()]
    plan = dict(id='Reading', source_ids=['Paper'], claim_ids=claims, context_ids=[], assumed=['带隙'],
                stories=[dict(story='哪些候选同时通过两项筛选？', claim_ids=claims,
                              supported_boundary='仅比较计算条件，不判断催化活性', gaps=['实验活性'])],
                selected_story=0, paragraphs=paragraphs)
    project.put('plan', plan)
    for key in ('Intersection', 'Width', 'Position'):
        project.put('unit', units[key])
    project.export(root / 'entry-order.md', clean=True)
    project.export(root / 'reading-order.md', clean=True, order_plan='Reading')
    state = project.load()
    for filename, options in [('titles', dict(view='titles')), ('prefix', dict(view='prose', through='Width')),
                               ('complete', dict(view='prose'))]:
        with (root / (filename + '.md')).open('x', encoding='utf-8') as f:
            print(read_path(state, project.root, 'Reading', **options), file=f)
    return project


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 run.py NEW_PROJECT_DIRECTORY')
    build(sys.argv[1])

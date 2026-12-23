import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/argument-architect/scripts'))
from awh.composition import compose
from awh.contracts import ContractError
from awh.release import packet, record
from awh.runtime import Project


class CompositionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root/'source.txt').write_text('Results and negative control')
        self.p = Project(self.root/'original')
        data = dict(author='writer', paper='source.txt', citation='fixture', story='Rate or yield?',
                    scope='Two runs', sections=[
            dict(id='rate', title='Rate', why='The endpoints agree. ', comparison='Compare early rates.',
                 question='What differs?', finding='Faster at first', locator='p1', body='Initial slope rises.',
                 exceptions=[dict(text='The cold run reversed the difference.', locator='p2')]),
            dict(id='yield', title='Yield', why='Does the gain persist? ', comparison='Hold time fixed.',
                 question='Does it persist?', finding='No gain', locator='p3', body='Same yield.', exceptions=[])])
        compose(self.p, self.save(data))

    def save(self, value):
        path = self.root/'input.json'
        path.write_text(json.dumps(value))
        return path

    def test_rewrite_preserves_visible_exception_and_comparison(self):
        q = Project(self.root/'next')
        compose(q,self.save(dict(rate=dict(reason='shorten',body='Faster.'))),self.p.root)
        text = (q.root/'Results.md').read_text()
        self.assertIn('Faster.\n\nThe cold run reversed the difference.',text)
        self.assertIn('Does the gain persist? Hold time fixed.',text)
        self.assertIn('Initial slope rises.',(self.p.root/'Results.md').read_text())
        self.assertFalse(q.status()['final_export_ready'])

    def test_drop_rejected_and_correction_recoverable(self):
        q = Project(self.root/'next')
        with self.assertRaises(ContractError):
            compose(q,self.save(dict(rate=dict(reason='shorten',exceptions=[]))),self.p.root)
        edit=dict(before='The cold run reversed the difference.',text='The cold run was inconclusive.',
                  locator='p2 erratum', reason='source correction')
        compose(q,self.save(dict(rate=dict(reason='correct',correct=[edit]))),self.p.root)
        log=json.loads((q.root/'changes.json').read_text())
        self.assertEqual(log[0]['corrections'], [edit])
        self.assertIn(edit['text'],(q.root/'Results.md').read_text())

    def test_review_does_not_replace_science_and_expires(self):
        packet1 = packet(self.p.load(),'Reading')
        review=dict(snapshot=packet1['snapshot'], order_plan='Reading', reviewer='writer',
                    role='independent_reader', decision='approve', retelling='Faster initially',
                    transitions='Checks the endpoint', counterevidence='Cold case retained', sources='pp.1-3')
        with self.assertRaises(ContractError):
            record(self.p,review)
        review['reviewer']='reader'
        record(self.p,review)
        self.assertFalse(self.p.status()['final_export_ready'])
        self.assertEqual(self.p.status()['separate_reader_decision'],'approve')
        self.p.control('stop','pause test')
        self.assertEqual(self.p.status()['separate_reader_decision'],'stale')

    def test_prior_asset_drift_stops_revision(self):
        (self.p.root/'source.txt').write_text('replacement')
        with self.assertRaisesRegex(ContractError, 'source changed'):
            compose(Project(self.root/'next'), self.save({}), self.p.root)

    def test_author_only_cannot_release_and_approval_is_order_specific(self):
        # Simulate a full set of internal attestations on a disposable fixture.
        from awh.verify import text_digest
        entities = self.p.load()['entities']
        self.p.put('source',dict(entities['source']['Paper'], identity_status='confirmed',
                                  extraction_status='checked'))
        for item in entities['evidence'].values():
            self.p.put('evidence',item)
        supplied = dict(reviewer='writer', rationale='Synthetic internal review for the export test',
                        source_checks=[dict(source_id='Paper',locator='fixture',
                                            observation='Test endpoint',interpretation='Fixture only')],
                        checks=dict.fromkeys(('support','scope','attribution','alternatives','uncertainty'),'pass'))
        for claim in entities['claim'].values():
            self.p.assess(dict(supplied, claim_id=claim['id'],status='supported'))
        self.p.put('plan',entities['plan']['Reading'])
        for unit in entities['unit'].values():
            self.p.review_unit(dict(supplied, unit_id=unit['id'],text_sha256=text_digest(unit['text']),
                                    extracted_propositions=[unit['text']]))
        self.assertTrue(self.p.status()['local_review_ready'])
        out=self.root/'original/release.md'
        with self.assertRaises(ContractError):
            self.p.export(out,final=True,order_plan='Reading')
        decision=dict(snapshot=packet(self.p.load(),'Reading')['snapshot'], order_plan='Reading',
                      reviewer='separate fixture reader',role='independent_reader',decision='approve',
                      retelling='Faster initially',transitions='Checks yield next',
                      counterevidence='Cold run visible',sources='Fixture pp. 1–3')
        record(self.p,decision)
        with self.assertRaises(ContractError):
            self.p.export(out,final=True)
        self.p.export(out,final=True,order_plan='Reading')
        self.assertIn('The cold run reversed',out.read_text())

    def test_prediction_rehearsal_matches_actual_prose_and_survives_edits(self):
        from awh.composition import rehearse
        inputs = self.p.load()['composition']['spec']
        first, second = inputs['sections']
        first.update(expectations=['Faster start? ', 'Or a higher endpoint? '])
        second.update(expectations=['Same yield? ', 'More product? '])
        path = self.save(inputs)
        preview = rehearse(path, 'yield')
        self.assertEqual(preview, 'Faster at first\n\nDoes the gain persist? Same yield? More product? Hold time fixed.')
        q = Project(self.root/'contrast')
        compose(q,path)
        text = (q.root/'Results.md').read_text()
        self.assertIn(preview.split('\n\n')[1],text)
        self.assertLess(text.index('The cold run'),text.index('Faster at first'))
        self.assertTrue(text.strip().endswith('No gain'))
        self.assertEqual(q.load()['entities']['evidence']['E_rate_0']['observation'],first['body'])
        r = Project(self.root/'contrast2')
        compose(r,self.save({'rate':{'reason':'clarify', 'body':'Steeper initially.'}}),q.root)
        self.assertIn('Faster start? Or a higher endpoint?',(r.root/'Results.md').read_text())

    def test_route_moves_prose_and_carries_controls_into_the_supported_claim(self):
        from awh.composition import rehearse_route, rehearse, prepare
        data = self.p.load()['composition']['spec']
        start, end = data['sections']
        end['requires'] = ['rate']
        data.update(destination='yield', sections=[end,start])
        source = self.save(data)
        self.assertEqual([row['id'] for row in prepare(source)['sections']],['rate','yield'])
        self.assertTrue(rehearse(source,'yield').startswith('Faster at first'))
        self.assertNotIn('Faster at first', rehearse_route(source,'rate'))
        self.assertIn('The cold run reversed', rehearse_route(source))
        project = Project(self.root/'ordered')
        compose(project,source)
        text = (project.root/'Results.md').read_text()
        self.assertLess(text.index('The cold run'),text.index('Faster at first'))
        self.assertLess(text.index('Faster at first'),text.index('## Yield'))
        self.assertTrue(text.strip().endswith('No gain'))
        self.assertIn('E_rate_1',project.load()['entities']['claim']['C_yield']['evidence_ids'])
        updated = Project(self.root/'amended')
        compose(updated,self.save({'rate':dict(reason='clarify',body='Updated.')}),project.root)
        self.assertIn('Updated.',(updated.root/'Results.md').read_text())

    def test_shared_inputs_are_not_repeated_or_silently_dropped(self):
        from awh.composition import arrange
        rows = [dict(id='D',requires=['B','C']),dict(id='C',requires=['A']),
                dict(id='A'),dict(id='B',requires=['A'])]
        spec = dict(sections=rows, destination='D')
        self.assertEqual([r['id'] for r in arrange(spec)],list('ABCD'))
        rows[0]['requires'] = ['B']
        with self.assertRaisesRegex(ContractError,'Unplaced'):
            arrange(spec)
        rows[2]['requires'] = ['D']
        with self.assertRaisesRegex(ContractError,'cyclic'):
            arrange(spec)

    def test_pause_and_draft_an_independent_comparison_before_the_join(self):
        from awh.composition import rehearse_route, rehearse
        data = self.p.load()['composition']['spec']
        early, end = data['sections']
        gap = ' We cannot distinguish transport from conversion.'
        early['open_question'] = gap
        side = dict(end, id='mix', requires=['rate'], finding='Stirring had no effect.',
                    why='Transport? ', comparison='Vary stirring.', exceptions=[])
        end.update(requires=['rate'], why='')  # motivation not written yet
        join = dict(end, id='join', requires=['mix','yield'], why='Which gains survive? ')
        data.update(destination='join', sections=[early,side,end,join], gaps=[gap])
        src = self.save(data)
        prefix = rehearse_route(src, through='mix')
        self.assertIn(side['finding'],prefix)
        self.assertNotIn(end['comparison'],prefix)
        isolated = rehearse(src,'yield',premises=True)
        self.assertIn(gap,isolated)
        self.assertIn('cold run',isolated)
        self.assertNotIn('Stirring',isolated)
        self.assertTrue(isolated.endswith(end['comparison']))
        self.assertNotIn(end['finding'],isolated)
        end['why'] = 'Is the gain temporary? '
        q = Project(self.root/'branched')
        compose(q,self.save(data))
        r = Project(self.root/'shorter')
        compose(r,self.save({'rate':dict(reason='shorten',finding='Early gain.')}),q.root)
        records = r.load()['entities']
        self.assertIn('Early gain.'+gap,(r.root/'Results.md').read_text())
        self.assertEqual(records['plan']['Reading']['stories'][0]['gaps'],[gap])
        self.assertNotIn('E_mix_0', records['claim']['C_yield']['evidence_ids'])
        self.assertNotIn(gap, records['evidence']['E_rate_0']['observation'])

    def test_spine_and_paired_prose_survive_expansion_and_revision(self):
        from awh.composition import rehearse_route
        data = self.p.load()['composition']['spec']
        first, last = data['sections']
        data.update(destination='yield')
        last.update(requires=['rate'], body='', open_question=' Mechanism unknown.',
                    series={'initial': {'B':'B accelerated.', 'A':'A accelerated.'},
                            'final': {'A':' A plateaued.', 'C':'C plateaued.'}})
        src = self.save(data)
        spine, aligned = rehearse_route(src,spine=True).split('---')
        self.assertIn('The endpoints agree.',spine)
        self.assertNotIn('Does the gain persist?',spine)
        self.assertIn('cold run',spine)
        self.assertIn('Mechanism unknown.',spine)
        self.assertIn('B 缺 final',aligned)
        self.assertIn('C 缺 initial',aligned)
        self.assertNotIn('A 缺',aligned)
        q = Project(self.root/'paired')
        compose(q,src)
        r = Project(self.root/'paired2')
        compose(r,self.save({'yield':dict(reason='add context',body='Two series.')}),q.root)
        para = '\n\n'.join(['A accelerated. A plateaued.', 'B accelerated.', 'C plateaued.'])
        for text in (rehearse_route(self.save(data)), (q.root/'Results.md').read_text(),
                     (r.root/'Results.md').read_text(),
                     r.load()['entities']['evidence']['E_yield_0']['observation']):
            self.assertIn(para,text)
            self.assertNotIn('B 缺',text)
        patch = dict(reason='correct B', series={'initial': {'B':'B slowed.'}})
        z = Project(self.root/'corrected')
        compose(z,self.save({'yield':patch}),r.root)
        self.assertIn(para.replace('B accelerated.', 'B slowed.'), (z.root/'Results.md').read_text())
        last['series']['initial']['A'] = ''
        with self.assertRaises(ContractError):
            rehearse_route(self.save(data))

from test_studio import Project
from test_visual_review import reviewed
from studio import plan, routing, visual_review


class Repairs(Project):
    def setUp(self):
        super().setUp()
        self.audio()
        self.approve_plan()
        shots = self.get('shots')
        for shot in shots:
            shot['review'] = 'Fixture rights check'
            (self.root / shot['file']).write_bytes(shot['id'].encode())
        self.put('shots', shots)
        self.folder = visual_review.prepare(self.root)
        form = reviewed(self.folder)
        row = form['scenes']['V02']
        key = next(iter(row['comparisons']))
        row['comparisons'][key]['decision'] = 'revise'
        parts = plan.read(self.folder, 'manifest')['inputs']['items']['V02']['scene']['parts']
        part = next(p for p in parts if p['worker'] == 'motion_2d' and int(key) in p['choices'])
        row['parts'][part['id']]['decision'] = 'revise'
        row.update(decision='revise', fixes=[{'part': part['id'], 'choice': int(key), 'at': 11, 'worker': 'motion_2d',
                   'problem': 'Map moves before narration', 'fix': 'Delay six frames',
                   'retest': 'First movement lands on harbour'}])
        plan.save(self.folder / 'review.json', form)

    def submit(self):
        with self.assertRaises(ValueError):
            visual_review.clearance(self.root, submit=True)

    def test_dispatch_only_named_worker_and_preserve_review(self):
        with self.assertRaisesRegex(ValueError, 'Submit'):
            routing.dispatch_corrections(self.root)
        self.submit()
        before = (self.folder / 'review.json').read_bytes()
        batches = routing.dispatch_corrections(self.root, ['V02'])
        self.assertEqual(set(batches), {'motion_2d'})
        path = self.root / batches['motion_2d']['briefs'][0]
        brief = plan.read(path.parent, 'V02')
        self.assertEqual(brief['requests'][0]['fix'], 'Delay six frames')
        self.assertIn('/V02/1', brief['requests'][0]['id'])
        self.assertEqual(brief['rejected_render']['file'], 'shots/V02.mp4')
        self.assertTrue(brief['studies'])
        self.assertEqual(before, (self.folder / 'review.json').read_bytes())
        self.assertEqual(batches, routing.dispatch_corrections(self.root))
        with self.assertRaisesRegex(ValueError, 'no returned'):
            routing.dispatch_corrections(self.root, ['V01'])

    def test_changed_review_result_and_media_fail_closed(self):
        self.submit()
        result = plan.read(self.folder, 'result')
        result['requests'][0]['fix'] = 'Tampered fix'
        plan.save(self.folder / 'result.json', result)
        with self.assertRaisesRegex(ValueError, 'requests changed'):
            routing.dispatch_corrections(self.root)
        self.submit()
        form = plan.read(self.folder, 'review')
        form['scenes']['V02']['acceptance'] = 'Edited'
        plan.save(self.folder / 'review.json', form)
        with self.assertRaisesRegex(ValueError, 'changed'):
            routing.dispatch_corrections(self.root)
        (self.root / 'shots/V02.mp4').write_bytes(b'new render')
        with self.assertRaisesRegex(ValueError, 'Stale'):
            routing.dispatch_corrections(self.root)

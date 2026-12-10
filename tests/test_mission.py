import unittest
from mission import validate, settle_delay
from execute import run

class MissionTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate(['takeoff','nudge_up','land']), ['takeoff','nudge_up','land'])
    def test_invalid(self):
        for actions in ([], ['nudge_up']*13, ['arm'], ['kill'], ['takeoff','takeoff'], ['land','nudge_up'], ['nudge_up','takeoff'], 'land', [None]):
            with self.subTest(actions=actions), self.assertRaises(ValueError):
                validate(actions)
    def test_delay(self):
        self.assertEqual(settle_delay('climbing to 0.6 m, xy on, 8.0 s'),8.5)
        for text in ('not hovering','31.0 s','nudge accepted'):
            with self.assertRaises(ValueError): settle_delay(text)
    def test_abort(self):
        seen=[]; sleeps=[]
        def call(a):
            seen.append(a)
            return {'success':a=='takeoff','message':'8.0 s' if a=='takeoff' else 'not hovering'}
        self.assertEqual(run(['takeoff','nudge_forward','land'],call,sleeps.append,lambda _:None),2)
        self.assertEqual(seen,['takeoff','nudge_forward']); self.assertEqual(sleeps,[8.5])
    def test_missing_duration_aborts(self):
        seen=[]
        def call(a):
            seen.append(a); return {'success':True,'message':'accepted'}
        self.assertEqual(run(['nudge_up','land'],call,lambda _:None,lambda _:None),3)
        self.assertEqual(seen,['nudge_up'])
    def test_no_claim_of_trajectory(self):
        lines=[]
        self.assertEqual(run(['land'],lambda _: {'success':True,'message':'landing'},output=lines.append),0)
        self.assertIn('not verified',lines[-1])

if __name__ == '__main__': unittest.main()

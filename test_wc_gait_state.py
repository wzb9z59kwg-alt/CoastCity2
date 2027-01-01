"""Validate ordinary source locomotion and cancellation of stale dance in both emitted game modes."""
import subprocess,unittest
from pathlib import Path
import server

class OrdinaryLocomotion(unittest.TestCase):
    def test_actual_generated_states_and_speed_bands(self):
        for html in (server.HTML,server.PEACEFUL_HTML):
            for name in ('test_wc_gait_state.cjs','test_wc_gait_speed.cjs','test_wc_gait_lowfps.cjs'):
                with self.subTest(mode='main' if html is server.HTML else 'peace',test=name):
                    subprocess.run(['node',str(Path(__file__).with_name(name))],input=html,check=True)
if __name__=='__main__':unittest.main()

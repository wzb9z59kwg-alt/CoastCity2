"""Regression: the release gate validates guarded script bytes and split delivery."""
import hashlib
import unittest
import server

class OnlineReleaseScript(unittest.TestCase):
 def test_original_and_guarded_scripts(self):
  self.assertTrue(server._release_online_script(server._FAST_ONLINE_EARLY))
  for fragment in (server._FAST_ONLINE_LATE,server._NATIVE_ONLINE_TIMING):
   self.assertTrue(server._release_online_script(fragment,postboot=True))
   self.assertFalse(server._release_online_script(fragment))
   self.assertFalse(server._release_online_script(fragment.replace(b'window.',b'globalThis.',1),postboot=True))
   body=server._wcFullNamespace(fragment)[len(b'<script>'):-len(b'</script>')]
   guarded=b'if(window.ccReady===true){\n'+body+b'\n}\n'
   path=next(p for p,members in server._IV_ENGINE_MEMBERS.items() if guarded in members)
   saved=server._IV_ENGINE_ASSETS[path]
   try:
    server._IV_ENGINE_ASSETS[path]=(saved[0]+b' ',saved[1])
    self.assertFalse(server._release_online_script(fragment,postboot=True))
   finally:
    server._IV_ENGINE_ASSETS[path]=saved

if __name__=='__main__':unittest.main()

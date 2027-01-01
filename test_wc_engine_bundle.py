"""Exact engine script order, content identity, request count and native error boundaries."""
import hashlib,json,re,unittest,os
import server
from wc_engine_bundle import encode_members,PATTERN,remove_dead_radio
class EngineBundle(unittest.TestCase):
 def test_exact_main_and_family(self):
  main=[m[2] for m in PATTERN.finditer(server.HTML)]
  index=next(i for i,s in enumerate(main) if b'function makeRegion(' in s and len(s)>100000)
  self.assertEqual(len(server._IV_ENGINE_PATHS),2)
  actual=tuple(s for p in server._IV_ENGINE_PATHS for s in server._IV_ENGINE_MEMBERS[p])
  self.assertEqual(actual,tuple(main[index:]))
  for p in server._IV_ENGINE_PATHS:
   code=server._IV_ENGINE_ASSETS[p][0]
   self.assertEqual(code,encode_members(server._IV_ENGINE_MEMBERS[p]))
   self.assertTrue(p.endswith(hashlib.sha256(code).hexdigest()+'.js'))
   self.assertEqual(server.START_HTML.count(('<script defer src="/ccsv'+p+'"></script>').encode()),1)
  family=[m[2] for m in PATTERN.finditer(server._FAMILY_FULL_HTML)];i=next(i for i,s in enumerate(family) if b'function makeRegion(' in s and len(s)>100000)
  self.assertEqual(len(server._FAMILY_ENGINE_ASSETS),2)
  expected=(family[i],encode_members(family[i+1:]))
  self.assertEqual(tuple(code for code,z in server._FAMILY_ENGINE_ASSETS.values()),expected)
 def test_dead_radio(self):
  old=b'music=["", "data:audio/wav;base64,AAAA", "data:audio/wav;base64,BBBB", "data:audio/wav;base64,CCCC"];'
  active=b'["","https://example.invalid/a","https://example.invalid/b","https://example.invalid/c"]'
  self.assertEqual(remove_dead_radio(old+b'music.splice(0,music.length,...'+active+b');audio.loop=true;'),b'music='+active+b';audio.loop=true;')
  self.assertNotIn(b'data:audio/wav;base64,',server.HTML)
  self.assertNotIn(b'data:audio/wav;base64,',server._FAMILY_FULL_HTML)
 def test_native_boundaries(self):
  from playwright.sync_api import sync_playwright
  try:
   with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('WC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--single-process','--no-zygote'])
    p=b.new_page();p.goto('about:blank')
    p.evaluate("()=>{window.order=[];window.errors=[];addEventListener('error',e=>errors.push(e.message))}")
    bodies=(b"window.order.push('a');let standalone=42;throw Error('expected boundary');",b"'use strict';window.order.push('b'+standalone);try{notDeclared=3}catch(e){window.order.push('strict')} ",b"window.order.push('c');")
    p.add_script_tag(content=encode_members(bodies).decode())
    self.assertEqual(p.evaluate('window.order'),['a','b42','strict','c'])
    self.assertEqual(len(p.evaluate('window.errors')),1)
    self.assertIn('expected boundary',p.evaluate('window.errors')[0])
    b.close()
  except Exception:raise
if __name__=='__main__':unittest.main()

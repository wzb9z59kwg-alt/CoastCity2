"""Both generated modes expose authored CC BY vehicle credits to players."""
import io
from pathlib import Path
import server
from wc_author_cars import REG,serve
class Response:
 def __init__(self):self.status=None;self.headers={};self.wfile=io.BytesIO()
 def send_response(self,status):self.status=status
 def send_header(self,k,v):self.headers[k]=v
 def end_headers(self):pass
r=Response();serve(r,'/assets/wc-newcar-credits.txt')
assert r.status==200 and r.headers['Content-Type']=='text/plain; charset=utf-8'
data=r.wfile.getvalue();assert len(data)==int(r.headers['Content-Length'])
for key,v in REG.items():
 src=v['source']
 for q in (src['author'],src['name'],src['source_page'],src['license_url'],src['sha256']):
  assert q.encode() in data,(key,q)
assert b'Changes: source LOD2 selected' in data
for label,html in [('main',server.HTML),('peace',server.PEACEFUL_HTML)]:
 assert html.count(b"/assets/wc-newcar-credits.txt")==1,label
 assert b'VINISH.DE' in html and b'CC BY 4.0' in html,label
print('PASS license/author/source/changes link accessible in both settings menus and full credits route')

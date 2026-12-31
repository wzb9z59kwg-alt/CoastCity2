"""Start the original game on an ephemeral loopback port, without Render."""
import os
from pathlib import Path
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.chdir(root)
data=Path(os.environ.get('WC_DATA_DIR',str(Path(tempfile.gettempdir())/'wurst-city-offline')))
data.mkdir(parents=True,exist_ok=True)
os.environ.update(WC_OFFLINE='1',COAST_ACCOUNT_DB=str(data/'accounts.sqlite3'),CAVENTRA_IDEA_DB=str(data/'ideas.sqlite3'))
for key in ('LOBBY_PASSWORD','CAVENTRA_DEVELOPER_ONLY','CAVENTRA_IV_LA_PREVIEW'):
    os.environ.pop(key,None)
import server
with server.LobbyServer(('127.0.0.1',0),server.Handler) as httpd:
    print(f'WC_OFFLINE_READY {httpd.server_address[1]}',flush=True)
    httpd.serve_forever()

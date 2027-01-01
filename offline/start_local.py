"""Start the original game on a loopback port, without Render."""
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
from offline.local_origin import bind_offline_server, OfflineOriginError

try:
    httpd = bind_offline_server(
        server.LobbyServer, server.Handler, data,
        stable=os.environ.get('WC_OFFLINE_STABLE_ORIGIN') == '1'
    )
except (OfflineOriginError, OSError) as exc:
    # Only the child process can emit readiness; never navigate to a
    # different service if the saved port is unavailable.
    message = str(exc).replace('\r', ' ').replace('\n', ' ')
    print(f'WC_OFFLINE_ERROR {message}', flush=True)
    raise SystemExit(1)
with httpd:
    print(f'WC_OFFLINE_READY {httpd.server_address[1]}',flush=True)
    httpd.serve_forever()

"""Run exact emitted title/native JS client callbacks with a real test server."""
import os, subprocess, tempfile, threading
with tempfile.TemporaryDirectory() as d:
    os.environ['COAST_ACCOUNT_DB']=os.path.join(d,'accounts.sqlite3')
    import server
    html=os.path.join(d,'actual.html')
    with open(html,'wb') as file:file.write(server.HTML)
    host=server.LobbyServer(('127.0.0.1',0),server.Handler)
    thread=threading.Thread(target=host.serve_forever,daemon=True);thread.start()
    try:
        subprocess.run(['node','test_wc_newcity_online_client.cjs'],check=True,env=dict(os.environ,QA_HTML=html,QA_ORIGIN='http://127.0.0.1:'+str(host.server_port)),timeout=60)
    finally:host.shutdown();host.server_close();thread.join(timeout=3)

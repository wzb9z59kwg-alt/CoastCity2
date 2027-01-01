"""Install Crown City's title UI after the existing game adapters.
No save migration or gameplay change; existing native controls own all actions.
"""
from pathlib import Path
ROOT=Path(__file__).parent
ASSETS={'/assets/crown-menu-v1/background.jpeg':('crown_menu_background.jpeg','image/jpeg'),
        '/assets/crown-menu-v1/michael.webp':('crown_menu_michael.webp','image/webp'),
        '/assets/crown-menu-v1/niko.webp':('crown_menu_niko.webp','image/webp'),
        '/assets/crown-menu-v1/claude.webp':('crown_menu_claude.webp','image/webp'),
        '/assets/crown-menu-v1/portraits.webp':('crown_menu_portraits.webp','image/webp')}
def apply(source):
    def one(a,b):
        nonlocal source
        if source.count(a)!=1:raise RuntimeError('Crown menu anchor '+repr(a[:100])+': '+str(source.count(a)))
        source=source.replace(a,b,1)
    one(b"const onlineButton=document.createElement('button'),soloButton=document.createElement('button'),nameInput=document.createElement('input'),classicButton=document.createElement('button');",
        b"const onlineButton=document.createElement('button'),soloButton=document.createElement('button'),nameInput=document.createElement('input'),classicButton=document.createElement('button');onlineButton.id='wcCrownGeoOnline';soloButton.id='wcCrownGeoFree';nameInput.id='wcCrownGeoName';classicButton.id='wcCrownClassic';status.id='wcCrownGeoStatus';")
    one(b'actions.insertBefore(button,soloButton);',b"button.id='wcCrownGeoLoad';actions.insertBefore(button,soloButton);")
    one(b"accountButton.onclick=panelShow;actions.append(nameInput,onlineButton,soloButton,accountButton,classicButton,status);",
        b"accountButton.id='wcCrownAccount';accountButton.onclick=panelShow;actions.append(nameInput,onlineButton,soloButton,accountButton,classicButton,status);")
    # Full-bleed title hides the 3D game canvas. Avoid rendering invisible frames,
    # keep the normal frame tick, background source streaming and boot validation.
    one(b'if(!mapOpen&&!ivTrip){render();',b'if(!mapOpen&&!ivTrip&&!window.wcCrownTitleActive?.()){render();')
    css=ROOT.joinpath('wc_crown_menu.css').read_bytes()
    js=ROOT.joinpath('wc_crown_menu.js').read_bytes()
    if source.count(b'</body>')!=1:raise RuntimeError('Crown menu body anchor')
    return source.replace(b'</body>',b'<style>'+css+b'</style><script>'+js+b'</script></body>',1)

def serve(handler,path):
    name,mime=ASSETS[path]
    p=ROOT/name
    if not p.is_file():return handler.respond(503,{'error':'Menu artwork missing'})
    data=p.read_bytes()
    handler.send_response(200);handler.send_header('Content-Type',mime)
    handler.send_header('Cache-Control',('private' if __import__('os').environ.get('LOBBY_PASSWORD','') else 'public')+', max-age=86400')
    handler.send_header('Content-Length',str(len(data)));handler.send_header('X-Content-Type-Options','nosniff')
    handler.end_headers()
    try:handler.wfile.write(data)
    except (BrokenPipeError,ConnectionResetError):pass

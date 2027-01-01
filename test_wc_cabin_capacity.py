"""Real geographic lobby seating capacity regression with existing rows preserved."""
import ast,math
from pathlib import Path
src=Path('server.py').read_text()
if 'capacity=2 if driver.get' not in src:
    from wc_cabin_motion import apply_backend
    src=apply_backend(src)
tree=ast.parse(src)
names={'_miami_driver','_miami_detach','_miami_sync_riders','_miami_public','_miami_request_seat'}
ns={'math':math,'MIAMI_PLAYERS':{}}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),'server.py','exec'),ns)
vehicle='f'*24
def row(i,seat='foot',key=None):
    return {'slot':i,'name':str(i),'lon':-80.1,'lat':25.78,'heading':90,'v':0.,'alt':0.,'drive':seat=='driver','seat':seat,'seatIndex':0 if seat=='driver' else -1,'vehicleId':vehicle if seat=='driver' else '', 'carModel':key}
for key in ('sedan','suv','black','classic','luxury','van','sport','hyper',None):
    cap=2 if key in ('sport','hyper') else 4
    players=ns['MIAMI_PLAYERS'];players.clear();players.update({i:row(i,'driver' if i==0 else 'foot',key if i==0 else None) for i in range(5)})
    fn=ns['_miami_request_seat']
    for i in range(1,cap):
        result=fn(players[i],{'op':'board','vehicleId':vehicle},1);assert result[0]==200 and players[i]['seatIndex']==i
    assert fn(players[cap],{'op':'board','vehicleId':vehicle},2)[0]==409
    # A legitimate occupied seat is neither detached nor reassigned during a retry.
    assert fn(players[1],{'op':'board','vehicleId':vehicle},3)[0]==200 and players[1]['seatIndex']==1
    assert fn(players[1],{'op':'leave','vehicleId':vehicle},4)[0]==200
    assert fn(players[cap],{'op':'board','vehicleId':vehicle},5)[0]==200 and players[cap]['seatIndex']==1
print('PASS eight source models + legacy default, correct passenger capacities, leave/reuse and existing identity preserved')

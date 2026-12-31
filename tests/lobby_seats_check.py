"""Regression: real lobby/seat handlers, isolated process with synthetic account identity."""
from unittest.mock import patch
import time, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

def account(token):
    return token if isinstance(token,str) and token.startswith('qa-') else None

def join(handler,i):
    data={'account_token':f'qa-{i}', 'joinNonce':f'{i:032x}'}
    status,result=handler('join',data)
    assert status==200,(i,status,result)
    assert handler('join',data)[1]['token']==result['token']
    assert handler('join',{**data,'joinNonce':'f'*32})[0]==409
    return result

with patch.object(server.coast_accounts,'identity',account):
    for handler in (server.process,server.miami_process):
        rows=[join(handler,i) for i in range(1,31)]
        assert len({r['slot'] for r in rows})==30
        assert handler('join',{'account_token':'qa-31','joinNonce':'a'*32})[0]==409
        assert handler('leave',{'token':rows[9]['token']})[0]==200
        assert join(handler,31)['slot']==rows[9]['slot']
        assert handler('join',{'account_token':'invalid'})[0]==403
    print('PASS: both lobbies, 30 slots, nonce retry, duplicate rejection and slot reuse')
    # Seat reservation on the actual Classic server handler, with the driver stationary.
    now=time.monotonic()
    tokens=list(server.PLAYERS)
    driver=tokens[0]
    cid='qa-test-car'
    for i,token in enumerate(tokens[:5]):
        p=server.PLAYERS[token]
        p['state']=server.state({'x':0,'z':0,'region':0,'visible':True,'seat':'driver' if i==0 else 'foot','carId':cid if i==0 else ''})
        p['last']=now
    def seat(token,op='board'):
        return server.process('seat',{'token':token,'region':0,'carId':cid,'op':op})
    for i,t in enumerate(tokens[1:4],1):
        status,result=seat(t)
        assert status==200 and result['seatIndex']==i,(status,result)
        assert seat(t)[1]['seatIndex']==i
    assert seat(tokens[4])[0]==409
    assert seat(tokens[2],'leave')[0]==200
    assert seat(tokens[4])[1]['seatIndex']==2
    print('PASS: four occupants incl. driver, unique passenger reservations, no fifth occupant, seat reuse')

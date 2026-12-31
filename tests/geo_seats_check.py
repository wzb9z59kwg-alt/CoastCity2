"""Actual geographic lobby handler: driver plus 3 passengers, authority and lifecycle."""
from pathlib import Path
import sys,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
base={'lon':-80.185,'lat':25.780}
def call(token,action='state',**data):
    if action=='state':server.MIAMI_PLAYERS[token]['last']=0
    return server.miami_process(action,{'token':token,**data})
def require(result,status=200):
    assert result[0]==status,result
    return result[1]
with patch.object(server.coast_accounts,'identity',lambda t:t if isinstance(t,str) and t.startswith('user') else None):
    tokens=[require(server.miami_process('join',{'account_token':f'user{i}'}))['token'] for i in range(6)]
    for t in tokens:require(call(t,**base,drive=False))
    driver=require(call(tokens[0],**base,drive=True))['self']
    cid=driver['vehicleId']
    assert driver['seatIndex']==0 and len(cid)==24
    def board(t,vehicle=cid):return call(t,'seat',op='board',vehicleId=vehicle)
    for i,t in enumerate(tokens[1:4],1):
        row=require(board(t))['self']
        assert row['seatIndex']==i and row['seat']=='passenger' and row['vehicleId']==cid
        assert require(board(t))['self']['seatIndex']==i
    require(board(tokens[4]),409)
    require(board(tokens[0]),409)
    # Passengers cannot drive or spoof position; movement comes from the driver.
    p=require(call(tokens[1],lon=-80.3,lat=25.9,drive=True,v=40,alt=200))['self']
    assert p['seat']=='passenger' and p['lon']==base['lon'] and p['alt']==0 and not p['drive']
    move={**base,'lon':base['lon']+.00015}
    require(call(tokens[0],**move,drive=True,v=8))
    assert require(call(tokens[1],**base))['self']['lon']==move['lon']
    require(call(tokens[1],'seat',op='leave',vehicleId=cid),409)
    require(call(tokens[0],**move,drive=True,v=0))
    require(call(tokens[1],'seat',op='leave',vehicleId=cid))
    require(call(tokens[4],**move,drive=False))
    assert require(board(tokens[4]))['self']['seatIndex']==1
    # Invalid request and a far-away player cannot capture a seat.
    require(board(tokens[5],'bad'),400)
    require(call(tokens[2],'seat',op='leave',vehicleId=cid))
    require(call(tokens[5],lon=-80.3,lat=25.9))
    require(board(tokens[5]),409)
    # Driver disconnect, expiration and re-entry never hijack old seats.
    require(call(tokens[0],'leave'))
    assert require(call(tokens[3],**move))['self']['seat']=='foot'
    assert require(call(tokens[4],**move))['self']['vehicleId']==''
    replacement=require(call(tokens[3],**move,drive=True))['self']['vehicleId']
    assert replacement!=cid
    assert require(board(tokens[4],replacement))['self']['seatIndex']==1
    server.MIAMI_PLAYERS[tokens[3]]['seen']=time.monotonic()-server.MIAMI_TTL-1
    assert require(call(tokens[4],**move))['self']['seat']=='foot'
print('PASS: geographic driver + three seats, no fifth, retry, authority, motion, release, disconnect, expiration')

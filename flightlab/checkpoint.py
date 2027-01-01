"""Rally orbital boundary checks adapted for game-independent snapshots."""
import math
import struct
from .motion import validate
from .rules import require

I=struct.Struct('<i')
HEADER=struct.Struct('<16sBiiqd')


def encode_packets(packets):
    return bytes([len(packets)])+b''.join(I.pack(len(p))+p for p in packets)


def packets(data):
    require(data, 'empty motion')
    count=data[0]
    require(count in (1,2),'solver count')
    result=[]
    cursor=1
    for _ in range(count):
        require(cursor+4 <= len(data), 'missing length')
        size=I.unpack_from(data,cursor)[0]
        cursor+=4
        require(64<size<8192,'motion length')
        result.append(data[cursor:cursor+size])
        cursor+=size
    require(cursor==len(data),'incomplete motion')
    return result


def invariant(old,new,verb,slots):
    require(new.ut>old.ut and new.parts==old.parts and new.people==old.people and
            new.fuel.keys()==old.fuel.keys() and all(q<=old.fuel[k]+1e-6 for k,q in new.fuel.items()
                if k[1]=='MonoPropellant'),'identity, clock or propellant')
    if verb=='DOCK':
        require(len(old.ids)==2 and new.ids==(old.ids[0],),'unsupported union')
    elif verb=='SPLIT':
        require(len(old.ids)==1 and len(new.ids)==2 and old.ids[0]==new.ids[0] and
                new.ids[1] not in slots,'reused address')
    else:
        require(new.ids==old.ids and len(new.ids)==2 and new.ports==['Ready']*2 and
            all(old.summary[k]['shape']==new.summary[k]['shape'] for k in old.ids),'partition changed')


def prove(v,packet,nonce,generation,step):
    vectors={}
    frames=packets(packet)
    require(len(frames) <= len(v.ids), 'extra solver')
    cfg=dict(routes=[[0,nonce]],motion_kind=8,encounter=True,turnaround=True)
    for i,frame in enumerate(frames):
        indices=(i,) if len(frames)==2 else range(len(v.ids))
        bodies=validate(cfg,'freeze',frame,v,generation,indices,step,vectors)
        require(len(bodies)==8//len(frames),'missing body')
    if len(v.ids)==2:
        return geometry(*vectors.values())
    return None


def geometry(first,second):
    delta=[b-a for a,b in zip(first,second)]
    distance=math.hypot(*delta[:3])
    require(distance > 0, "coincident centers")
    return distance,sum(x*y for x,y in zip(delta[:3],delta[3:]))/distance

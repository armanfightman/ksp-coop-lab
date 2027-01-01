"""Only a checkpoint bound to a committed GAME can cross a physics epoch."""
import math
import struct
import uuid
from .rules import require


def validate(cfg, verb, frame, game, epoch=2, indices=(0,1), tick=None, vectors=None):
    cursor=0

    def read(fmt):
        nonlocal cursor
        fmt='<'+fmt
        values=struct.unpack_from(fmt, frame, cursor)
        cursor+=struct.calcsize(fmt)
        require(all(math.isfinite(x) for x in values if isinstance(x,float)), 'nonfinite motion')
        return values

    nonce,kind,step,generation,stamp,ut=read('16sBiiqd')
    expected=120 if verb=='freeze' else 170 if verb=='anchor' else 201
    if tick is not None:
        require(cfg.get('encounter') and verb=='freeze' and tick>0,'unexpected dynamic boundary')
        expected=tick
    require(nonce==uuid.UUID(cfg['routes'][0 if verb=='freeze' else 1][1]).bytes_le and stamp>0 and
            (kind,step,generation)==(cfg.get('motion_kind',7),expected,epoch) and
            abs(ut-float(game.ut))<.00001,'wrong motion header')
    ids=game.ids
    bodies={}
    for pid in (ids[i] for i in indices):
        ship=game.summary[pid]
        parts={u:(p,0 if u==parent else parent) for u,p,name,parent,*_ in ship['parts']}
        guid,*v=read('16s13d7f4BfB')
        if vectors is not None:
            vectors[ids.index(pid)]=v[:6]
        require(guid==uuid.UUID(pid).bytes_le and len(parts)==v[-1] and
                590000<math.hypot(*v[:3])<730000 and math.hypot(*v[3:6])<3000 and
                .999<math.hypot(*v[16:20])<1.001 and v[20:22]==[0,0] and
                v[22]==int(game.ships[pid].child('ACTIONGROUPS').value('RCS').split(',')[0]=='True'),
                'invalid flight state')
        for _ in range(v[-1]):
            u,p,parent,*pose,n=read('3I7fB')
            require(parts.pop(u,None)==(p,parent) and math.hypot(*pose[:3])<20 and
                    .999<math.hypot(*pose[3:])<1.001, 'invalid part')
            amounts=sorted(float(r[2]) for r in ship['resources'] if r[0]==u)
            tanks=[read('id') for _ in range(n)]
            if cfg.get('turnaround'):
                # KSP 1.12.5 stock resource IDs observed in the native panels.
                catalog={'ElectricCharge':1566956177,'MonoPropellant':-929029996}
                expected_tanks={catalog.get(k):float(q) for part,k,q,*_ in ship['resources'] if part==u}
                require(None not in expected_tanks and n==len(expected_tanks) and
                        all(k in expected_tanks and abs(q-expected_tanks[k])<1e-6 for k,q in tanks),
                        'resource binding')
            require(len(set(i for i,_ in tanks))==n==len(amounts) and
                    all(abs(x-y)<1e-6 for x,y in zip(amounts,sorted(y for _,y in tanks))),
                    'tank mismatch')
    if kind==8:
        x,y,z,dt=read('3df')
        require(math.hypot(x,y,z)<3000 and abs(dt-.02)<1e-8,'invalid step')
    for pid in (ids[i] for i in indices):
        eligible={r[0] for r in game.summary[pid]['parts']}
        count,=read('B')
        require(0<count<=len(eligible),'no dynamic body')
        for _ in range(count):
            u,*values=read('I3d3f')
            require(u in eligible and math.hypot(*values[:3])<3000 and
                    math.hypot(*values[3:])<10, 'invalid rigidbody')
            eligible.remove(u)
            bodies[u]=values
    require(cursor==len(frame),'trailing motion')
    return bodies

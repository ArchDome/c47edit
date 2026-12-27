import json,struct,numpy as np
d=open("J:/GameDev/C47/source-art/meshes/Agent 47.glb",'rb').read(); n,=struct.unpack_from('<I',d,12); g=json.loads(d[20:20+n]); b=d[28+n:]
T={5126:('f4',4),5123:('u2',2),5125:('u4',4),5121:('u1',1)}; K={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; t,s=T[a['componentType']]; k=K[a['type']]; st=v.get('byteStride',s*k); o=v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.array([np.frombuffer(b,'<'+t,k,o+j*st) for j in range(a['count'])])
def faces():
    for m in g['meshes']:
        for p in m['primitives']:
            mt=g['materials'][p['material']].get('name','') if 'material' in p else ''
            if 'TEXCOORD_0' not in p['attributes']: continue
            P=acc(p['attributes']['POSITION']); U=acc(p['attributes']['TEXCOORD_0']); I=acc(p['indices']).reshape(-1,3) if 'indices' in p else np.arange(len(P)).reshape(-1,3)
            for f in I: yield mt,U[f],P[f]

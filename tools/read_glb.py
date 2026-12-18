"""Read the uncompressed GLB files produced by geometry.py, independent of Blender."""
import struct,json
import numpy as np
def glb(path):
    buf=path.read_bytes()
    magic,version,size,length,typ=struct.unpack_from('<4sIII4s',buf)
    assert (magic,version,size,typ)==(b'glTF',2,len(buf),b'JSON'),path
    data=json.loads(buf[20:20+length])
    blen,tag=struct.unpack_from('<I4s',buf,20+length)
    assert tag==b'BIN\0' and length+28+blen==size
    binview=memoryview(buf)[28+length:]
    def acc(i):
        a=data['accessors'][i]
        view=data['bufferViews'][a['bufferView']]
        n={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        return np.frombuffer(binview,dtype={5126:'<f4',5125:'<u4'}[a['componentType']],count=a['count']*n,offset=view['byteOffset']).reshape(-1,n)
    return data,acc
def local(p):return p[..., [0,2,1]] * np.array([1,-1,1],dtype=p.dtype)
def primitives(mesh,get):
    for primitive in mesh['primitives']:
        a=primitive['attributes']
        idx=get(primitive['indices']).reshape(-1)
        yield primitive['material'],{k:get(ix)[idx] for k,ix in a.items()}

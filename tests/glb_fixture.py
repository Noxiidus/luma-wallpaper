"""Small generated textured/skinned glTF fixture, with no downloaded artwork."""
import json
import struct
import zlib


def make_glb(document=None):
    if document is not None:
        payload=json.dumps(document,separators=(',',':')).encode()
        payload+=b' '*((-len(payload))%4)
        return struct.pack('<4sII',b'glTF',2,20+len(payload))+struct.pack('<II',len(payload),0x4E4F534A)+payload
    binary=bytearray(); views=[]; accessors=[]
    def add_view(data):
        binary.extend(b'\0'*((-len(binary))%4));start=len(binary);binary.extend(data)
        views.append({'buffer':0,'byteOffset':start,'byteLength':len(data)})
        return len(views)-1
    def accessor(values,kind,count,components=5126,fmt='f',**extra):
        index=add_view(struct.pack('<'+fmt*len(values),*values))
        accessors.append({'bufferView':index,'componentType':components,'count':count,'type':kind,**extra})
        return len(accessors)-1
    position=accessor([-1,0,0,1,0,0,0,2,0],'VEC3',3,min=[-1,0,0],max=[1,2,0])
    normal=accessor([0,0,1]*3,'VEC3',3)
    uv=accessor([0,0,1,0,.5,1],'VEC2',3)
    joints=accessor([0,0,0,0]*3,'VEC4',3,5121,'B')
    weights=accessor([1,0,0,0]*3,'VEC4',3)
    times=accessor([0,1,2],'SCALAR',3,min=[0],max=[2])
    rotations=accessor([0,0,0,1,0,0,.7071068,.7071068,0,0,0,1],'VEC4',3)
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b'\x00\xff\x90\x40'))+chunk(b'IEND',b'')
    image=add_view(png)
    document={'asset':{'version':'2.0','generator':'Luma test fixture'},'scene':0,'scenes':[{'nodes':[0]}],
        'nodes':[{'name':'Rig','children':[1,2]},{'name':'Joint'},{'name':'Triangle','mesh':0,'skin':0}],
        'skins':[{'joints':[1],'skeleton':1}],
        'meshes':[{'primitives':[{'attributes':{'POSITION':position,'NORMAL':normal,'TEXCOORD_0':uv,'JOINTS_0':joints,'WEIGHTS_0':weights},'material':0}]}],
        'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.5},'doubleSided':True}],
        'textures':[{'source':0}],'images':[{'bufferView':image,'mimeType':'image/png'}],
        'animations':[{'name':'Joint wave','samplers':[{'input':times,'output':rotations,'interpolation':'LINEAR'}],'channels':[{'sampler':0,'target':{'node':1,'path':'rotation'}}]}],
        'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':accessors}
    payload=json.dumps(document,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
    binary.extend(b'\0'*((-len(binary))%4))
    total=12+8+len(payload)+8+len(binary)
    return struct.pack('<4sII',b'glTF',2,total)+struct.pack('<II',len(payload),0x4E4F534A)+payload+struct.pack('<II',len(binary),0x004E4942)+binary

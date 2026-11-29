import json
import struct
import zipfile

import pytest
from pydantic import ValidationError

from wallpaper_maker.gltf import validate_glb
from wallpaper_maker.models import Scene, World3D, Object3D
from wallpaper_maker.store import Store, ConflictError
from glb_fixture import make_glb


def test_old_scene_roundtrip_and_new_version():
    old={'id':'old','name':'Old scene','layers':[{'type':'text','text':'Still works'}]}
    assert Scene.model_validate(old).schema_version==1
    assert Scene(world=World3D(objects=[Object3D()])).schema_version==2


@pytest.mark.parametrize('world',[
    {'camera':{'position':[0,0,0],'target':[0,0,0]}},
    {'camera':{'fov':180}},
    {'camera':{'position':[float('nan'),0,1]}},
    {'objects':[{'scale':[1,0,1]}]},
    {'objects':[{'type':'script'}]},
    {'objects':[{'id':'a'},{'id':'a'}]},
    {'objects':[{'keyframes':{'scale_x':[{'time':0,'value':0}]}}]},
    {'objects':[{'keyframes':{'opacity':[{'time':0,'value':2}]}}]},
    {'objects':[{'keyframes':{'z':[{'time':10,'value':1},{'time':0,'value':2}]}}]},
    {'camera':{'keyframes':{'fov':[{'time':0,'value':2}]}}},
    {'objects':[{'type':'model','asset':'../../escape.glb'}]},
    {'objects':[{'type':'box','asset':'a'*64+'.glb'}]},
    {'objects':[{'texture':'a'*64+'.webm'}]},
    {'objects':[{}]*129},
])
def test_invalid_world(world):
    with pytest.raises(ValidationError):
        World3D.model_validate(world)


def test_3d_track_duration():
    with pytest.raises(ValidationError,match='3D keyframes'):
        Scene(duration=5,world={'objects':[{'keyframes':{'z':[{'time':6,'value':1}]}}]})


def test_glb_roundtrip_and_bundle(tmp_path):
    store=Store(tmp_path/'first');path=tmp_path/'rig.glb';path.write_bytes(make_glb())
    imported=store.import_asset(str(path))
    assert imported['type']=='model'
    assert imported['animations']==['Joint wave']
    scene=store.save(Scene(name='Rig test',world=World3D(objects=[Object3D(type='model',asset=imported['asset'])])),create=True)
    bundle=tmp_path/'rig.luma';store.export_bundle(scene.id,str(bundle))
    with zipfile.ZipFile(bundle) as archive:assert 'assets/'+imported['asset'] in archive.namelist()
    other=Store(tmp_path/'second');copy=other.import_bundle(str(bundle))
    assert copy.schema_version==2 and copy.id!=scene.id
    assert (other.assets/imported['asset']).read_bytes()==path.read_bytes()
    saved=other.get(copy.id);other.save(saved)
    with pytest.raises(ConflictError):other.save(saved)


@pytest.mark.parametrize('document',[
    {'asset':{'version':'1.0'}},
    {'asset':{'version':'2.0'},'images':[{'uri':'https://example.com/remote.png'}]},
    {'asset':{'version':'2.0'},'buffers':[{'uri':'../../secret','byteLength':10}]},
    {'asset':{'version':'2.0'},'extensionsUsed':['KHR_draco_mesh_compression']},
    {'asset':{'version':'2.0'},'buffers':[{'byteLength':1000}]},
])
def test_invalid_glb(document):
    with pytest.raises(ValueError):
        validate_glb(make_glb(document))


def test_glb_truncation_and_import_rejection(tmp_path):
    with pytest.raises(ValueError):validate_glb(make_glb()[:-4])
    path=tmp_path/'bad.glb';path.write_bytes(b'not a model')
    store=Store(tmp_path/'data')
    with pytest.raises(ValueError):store.import_asset(str(path))
    assert not list(store.assets.glob('*.glb'))


def test_3d_presets_seed_once(tmp_path):
    store=Store(tmp_path);scene=store.get('orbital-garden-3d');scene.name='Personal edits';store.save(scene)
    store.delete('violet-monoliths-3d')
    again=Store(tmp_path)
    assert again.get(scene.id).name=='Personal edits'
    assert len(again.list())==5

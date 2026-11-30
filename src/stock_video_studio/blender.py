"""Bounded Blender process protocol. No installations or silent executors."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
from uuid import uuid4

from .backup import _copy
from .configuration import decode_json, digest, encode_json, fields, require, text
from .reference_image import inspect_png
from .repository import now

WORKER='src/stock_video_studio/blender_scripts/worker.py'
MATH='src/stock_video_studio/blender_scripts/scene_math.py'


class Cancelled(Exception):pass


def binding(ws,path):
    from .backup import _fingerprint
    sha,size=_fingerprint(ws,path)
    return {'path':path,'sha256':sha,'bytes':size}


def verify(ws,item):
    fields(item,('path','sha256','bytes'))
    require(binding(ws,item['path'])==item,'Artifact/configuration hash changed.')
    return ws.path(item['path'])


def reserve(ws,prefix):
    path=ws.path(prefix);require(not os.path.lexists(path),'Attempt identity already exists.')
    ws._parents(prefix);path.mkdir()
    return prefix


def settings(value,build):
    fields(value,('frames','fps_num','fps_den','clip_kind','width','height','engine_id',
                  'view_transform','look','exposure'))
    require(type(value['frames']) is int and 2<=value['frames']<=1800,'Unsupported frame count.')
    require(type(value['fps_num']) is int and 1<=value['fps_num']<=32767 and
            type(value['fps_den']) is int and 1<=value['fps_den']<=1001,'Invalid rational FPS.')
    require(1<=value['fps_num']/value['fps_den']<=120 and value['frames']*value['fps_den']/value['fps_num']<=60,
            'Clip exceeds bounded MVP duration/FPS.')
    require(value['clip_kind'] in ('loop','start-end') and type(value['width']) is int and type(value['height']) is int and (value['width'],value['height'])==(3840,2160),
            'Only native 16:9 4K scene settings are enabled.')
    require(value['engine_id']==build['engine_id'],'Engine differs from probed Eevee.')
    for key in ('view_transform','look'):require(value[key]==build[key],'Use the exact probed color contract.')
    require(type(value['exposure']) in (int,float) and -10<=value['exposure']<=10 and round(value['exposure'],6)==value['exposure'],'Invalid exposure.')
    return decode_json(encode_json(value))


def motions(value,clip_kind):
    require(isinstance(value,list) and 1<=len(value)<=32,'Declare 1–32 analytic controls.')
    objects=set()
    for item in value:
        fields(item,('object','kind','axis','base','amplitude','cycles'))
        text(item['object']);require('\x00' not in item['object'] and item['object'] not in objects,'Duplicate/unsafe control object.')
        objects.add(item['object'])
        require(item['kind'] in ('rotation','rotation-range','oscillation','reveal') and type(item['axis']) is int and 0<=item['axis']<=2,
                'Unsupported transform control.')
        for key in ('base','amplitude'):require(type(item[key]) in (int,float) and -1000<=item[key]<=1000,'Invalid motion magnitude.')
        require(type(item['cycles']) is int and 1<=item['cycles']<=20,'Loop harmonic must be an integer.')
        require(clip_kind!='loop' or item['kind']!='reveal','Nonperiodic reveal cannot be a loop.')
        if item['kind']=='rotation-range':
            require(clip_kind=='start-end' and item['cycles']==1,'Bounded rotation requires one start-end interval.')
    return decode_json(encode_json(value))


class BlenderRunner:
    worker_path=WORKER
    def __init__(self,ws,executable):
        self.ws=ws;text(executable)
        require(not any(c in executable for c in ('\x00','\r','\n')),'Invalid Blender executable.')
        candidate=Path(executable).expanduser()
        if not candidate.is_absolute():candidate=Path(shutil.which(executable) or ws.path(executable))
        require(candidate.is_file() and os.access(candidate,os.X_OK),'Blender executable unavailable; no automatic installation.')
        self.executable=candidate.resolve()

    def identity(self):
        import hashlib
        hasher=hashlib.sha256()
        with self.executable.open('rb') as incoming:
            for block in iter(lambda:incoming.read(1024*1024),b''):hasher.update(block)
        return {'executable_sha256':hasher.hexdigest(),'worker':binding(self.ws,self.worker_path),'math':binding(self.ws,MATH)}

    def run(self,request,*,timeout=30,tick=None):
        require(type(timeout) in (int,float) and 0<timeout<=60,'Invalid process time budget.')
        root=Path(request['attempt_root']);prefix=root.relative_to(self.ws.root).as_posix()
        require(self.ws.path(prefix)==root and root.is_dir(),'Unknown attempt root.')
        report=Path(request['report']);report_relative=report.relative_to(self.ws.root).as_posix()
        require(self.ws.path(report_relative).is_relative_to(root) and not report.exists(),'Occupied/unsafe report.')
        identity=self.identity();run_id=uuid4().hex
        request_relative=prefix+'/request-'+run_id+'.json'
        self.ws._create(request_relative,encode_json(request))
        log=self.ws._create(prefix+'/process-'+run_id+'.log',b'')
        command=[str(self.executable),'--background','--factory-startup','--disable-autoexec',
                 '--python-exit-code','70','--python',str(self.ws.path(self.worker_path)),'--',str(self.ws.path(request_relative))]
        process=None;started=time.monotonic()
        with log.open('ab') as output:
            try:
                process=subprocess.Popen(command,cwd=root,stdout=output,stderr=subprocess.STDOUT,
                                         start_new_session=os.name!='nt')
                self.ws._create(prefix+'/process-'+run_id+'.json',encode_json({'pid':process.pid,'started_at':now(),
                              'attempt':prefix,'tool':identity}))
                while process.poll() is None:
                    if tick:tick(process.pid)
                    if time.monotonic()-started>=timeout:raise OSError('Blender time budget exceeded; attempt retained.')
                    time.sleep(.1)
                require(process.returncode==0,'Blender process failed; inspect retained log.')
            finally:
                if process is not None and process.poll() is None:
                    if os.name!='nt':os.killpg(process.pid,signal.SIGTERM)
                    else:process.terminate()
                    try:process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        if os.name!='nt':os.killpg(process.pid,signal.SIGKILL)
                        else:process.kill()
                        process.wait(timeout=5)
        require(self.identity()==identity,'Tool/script changed during process.')
        result=decode_json(self.ws.read_bytes(report_relative))
        fields(result,('schema_version','action','ok','build'),('inventory','scene','configured','smoke','frame'))
        require(type(result['schema_version']) is int and result.get('schema_version')==1 and result.get('ok') is True and result.get('action')==request['action'],
                'Blender report missing/invalid.')
        check_build(result['build'])
        return {'result':result,'report':binding(self.ws,report_relative),'tool':identity}


def check_build(build):
    fields(build,('version','build_hash','bundled_python','engine_id','view_transform','look'))
    require(isinstance(build['version'],list) and len(build['version'])==3 and
            all(type(v) is int for v in build['version']) and (4,2,0)<=tuple(build['version'])<(6,0,0),
            'Unsupported Blender version.')
    require(build['engine_id'] in ('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'),'No supported probed Eevee identifier.')
    for key in ('build_hash','bundled_python','view_transform','look'):text(build[key])


def probe(ws,runner):
    with ws._writer():
        prefix=reserve(ws,'runtime/jobs/blender-probe-'+uuid4().hex)
        request={'action':'probe','attempt_root':str(ws.path(prefix)),'report':str(ws.path(prefix+'/blender-report.json'))}
        receipt=runner.run(request)
        path=prefix+'/capability.json';ws._create(path,encode_json(receipt))
    return path


def capability(ws,path,runner):
    record=decode_json(ws.read_bytes(path));fields(record,('result','report','tool'))
    verify(ws,record['report']);require(record['tool']==runner.identity(),'Toolchain changed since probe.')
    require(record['result']==decode_json(ws.read_bytes(record['report']['path'])) and
            record['result']['action']=='probe','Not a probe receipt.')
    check_build(record['result']['build'])
    return record['result']['build']


def verify_smoke(ws,receipt,root,settings_value):
    result=receipt['result'];verify(ws,receipt['report'])
    require(isinstance(result,dict),'Malformed smoke report.')
    require(result['action']=='smoke' and result['ok'] is True,'Missing reopen/render proof.')
    require(result==decode_json(ws.read_bytes(receipt['report']['path'])),'Smoke report/receipt mismatch.')
    smoke=result['smoke'];require(len(smoke['images'])==2,'Two bounded smoke frames required.')
    expected=[1,settings_value['frames']+1 if settings_value['clip_kind']=='loop' else settings_value['frames']]
    require(smoke['frames']==expected,'Unexpected smoke frame range.')
    images=[]
    for path in smoke['images']:
        relative=Path(path).relative_to(ws.root).as_posix();p=ws.path(relative)
        require(p.is_relative_to(ws.path(root)),'Smoke artifact escaped attempt.')
        info=inspect_png(ws.read_bytes(relative));require((info['width'],info['height'])==(320,180),'Smoke size mismatch.')
        images.append(binding(ws,relative))
    states=smoke['endpoint_transforms'];require(isinstance(states,list) and len(states)==2 and bool(states[0]),'Missing endpoint states.')
    if settings_value['clip_kind']=='loop':
        require(states[0].keys()==states[1].keys(),'Endpoint objects differ.')
        for name,left in states[0].items():
            right=states[1][name]
            require(len(left)==len(right)==16 and all(type(a) in (int,float) and type(b) in (int,float) and abs(a-b)<1e-4
                    for a,b in zip(left,right)),'Periodic endpoint transform mismatch.')
    return images

"""Explicit SDR delivery profiles and existing-tool adapters. No installation."""
import hashlib
from uuid import uuid4

from .blender import BlenderRunner, WORKER, MATH, binding, verify, reserve
from .configuration import decode_json, encode_json, fields, identifier, require, version
from .preview_media import FFmpegInspector, media_properties
from .reference_image import decode_png

CONTRACT='phase-5-delivery-v001'
RENDER_WORKER='src/stock_video_studio/blender_scripts/render_worker.py'
# Explicit pixel conversion, then explicit output tags. Tags alone are not a transform.
SDR_FILTER='scale=iw:ih:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv444p,colorspace=iall=bt709:itrc=iec61966-2-1:irange=tv:all=bt709:range=tv:format=yuv420p'


def validate_profile(value):
    fields(value,('schema_version','id','version','scope','native','hd','crf','preset','source_transfer','color_primaries',
                  'color_transfer','color_matrix','color_range','frame_timeout'))
    require(type(value['schema_version']) is int and value['schema_version']==1,'Unsupported delivery profile.')
    identifier(value['id']);version(value['version']);require(value['scope'] in ('production','fixtures'),'Declare profile scope.')
    for size in (value['native'],value['hd']):
        require(isinstance(size,list) and len(size)==2 and all(type(n) is int and n>0 and n%2==0 for n in size) and
                size[0]*9==size[1]*16,'Even 16:9 delivery sizes required.')
    require(value['hd'][0]<value['native'][0]<=3840,'HD must be a downscale, never an upscale.')
    if value['scope']=='production':require(value['native']==[3840,2160] and value['hd']==[1920,1080],'Initial production delivery is native 4K plus Full HD.')
    require(value['source_transfer']=='iec61966-2-1' and value['color_primaries']==value['color_transfer']==value['color_matrix']=='bt709'
            and value['color_range']=='tv','Only the explicit sRGB to limited BT.709 SDR contract is enabled.')
    require(type(value['crf']) is int and 0<=value['crf']<=51 and value['preset'] in ('fast','medium','slow'),'Invalid explicit H.264 settings.')
    require(type(value['frame_timeout']) is int and 1<=value['frame_timeout']<=60,'Frame deadline is 1–60 seconds.')
    return value


class DeliveryProfiles:
    def __init__(self,ws):self.ws=ws
    def create(self,value):
        validate_profile(value)
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/intake/delivery-profiles/'+value['id']+'/'+value['version'])
            path=prefix+'/profile.json';self.ws._create(path,encode_json(value))
        return path
    def load(self,path):
        raw=self.ws.read_bytes(path);value=validate_profile(decode_json(raw))
        require(path=='runtime/intake/delivery-profiles/'+value['id']+'/'+value['version']+'/profile.json' and raw==encode_json(value),'Select a published immutable delivery profile.')
        return value


def frame_info(ws,path,size):
    require(ws.path(path).stat().st_size<=32*1024*1024,'Render frame exceeds PNG bound.')
    info,rgba=decode_png(ws.read_bytes(path),include_pixels=True)
    require([info['width'],info['height']]==size,'Render frame is not the planned native dimensions.')
    require(rgba[3::4]==b'\xff'*(info['width']*info['height']),'Initial delivery requires opaque frames.')
    return info


def delivery_properties(report,expected,profile):
    info=media_properties(report,expected);stream=report['streams'][0]
    require(all(stream.get(key)==profile[field] for key,field in
                (('color_primaries','color_primaries'),('color_transfer','color_transfer'),('color_space','color_matrix'),('color_range','color_range'))),
            'Delivery color tags/range are wrong or unknown.')
    return info


class FrameRunner(BlenderRunner):
    worker_path=RENDER_WORKER
    def identity(self):
        result=super().identity();result['scene_adapter']=binding(self.ws,WORKER);return result


class DeliveryBackend:
    is_fixture=False
    def __init__(self,ws,*,blender='blender',ffmpeg='ffmpeg',ffprobe='ffprobe'):
        self.ws=ws;self.blender=blender;self.media=FFmpegInspector(ws,ffmpeg=ffmpeg,ffprobe=ffprobe)
    def identity(self,kind='render'):
        tools={}
        for name,path in self.media.tools.items():
            h=hashlib.sha256()
            with path.open('rb') as incoming:
                for block in iter(lambda:incoming.read(1024*1024),b''):h.update(block)
            tools[name]=h.hexdigest()
        if kind!='media':tools['blender']=FrameRunner(self.ws,self.blender).identity()
        return tools
    def render_frame(self,source,root,output,index,settings,profile,*,tick):
        runner=FrameRunner(self.ws,self.blender)
        result=runner.run({'action':'render-frame','attempt_root':str(self.ws.path(root)),
            'report':str(self.ws.path(root+'/blender-frame-'+uuid4().hex+'.json')),
            'source':str(self.ws.path(source)),'source_root':str(self.ws.path(source).parent),
            'output':str(self.ws.path(output)),'index':index,'settings':settings},timeout=profile['frame_timeout'],tick=lambda pid:tick())
        require(result['result']['frame']['index']==index and result['result']['frame']['output']==str(self.ws.path(output)),'Frame report/index mismatch.')
        return result
    def encode(self,frames,root,output,fps,profile,*,tick):
        source=reserve(self.ws,root+'/encode-input')
        from .backup import _copy
        for n,path in enumerate(frames,1):_copy(self.ws,path,self.ws,source+f'/{n:06d}.png')
        self.media._run('ffmpeg',['-nostdin','-v','error','-xerror','-n','-framerate',fps,'-start_number','1','-i',
            str(self.ws.path(source+'/%06d.png')),'-frames:v',str(len(frames)),'-an','-vf',SDR_FILTER,
            *self._encoding(profile),str(self.ws.path(output))],root,tick)
    def _encoding(self,profile):
        return ['-c:v','libx264','-crf',str(profile['crf']),'-preset',profile['preset'],'-pix_fmt','yuv420p',
                '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-movflags','+faststart']
    def convert(self,source,root,output,size,profile,*,tick):
        original=binding(self.ws,source)
        self.media._run('ffmpeg',['-nostdin','-v','error','-xerror','-n','-protocol_whitelist','file,pipe','-i',str(self.ws.path(source)),
            '-map','0:v:0','-an','-sn','-dn','-vf',f'scale={size[0]}:{size[1]}:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv',
            '-fps_mode','passthrough',*self._encoding(profile),str(self.ws.path(output))],root,tick)
        require(binding(self.ws,source)==original,'Conversion changed the native original.')
    def inspect(self,path,root,expected,profile,*,tick):
        source=binding(self.ws,path)
        args=['-v','error','-protocol_whitelist','file,pipe','-count_frames','-show_streams','-show_format','-show_frames',
              '-show_entries','stream=codec_type,codec_name,pix_fmt,width,height,sample_aspect_ratio,field_order,avg_frame_rate,r_frame_rate,nb_read_frames,duration,color_primaries,color_transfer,color_space,color_range:format=format_name,duration:frame=best_effort_timestamp_time',
              '-of','json',str(self.ws.path(path))]
        raw=self.media._run('ffprobe',args,root,tick);info=delivery_properties(decode_json(raw),expected,profile)
        self.ws._create(root+'/delivery-probe-'+uuid4().hex+'.json',raw)
        self.media._run('ffmpeg',['-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe','-i',str(self.ws.path(path)),
            '-map','0:v:0','-an','-sn','-dn','-f','null','-'],root,tick)
        require(binding(self.ws,path)==source,'Encoded output changed during verification.')
        return {**info,'full_decode':True,'color':{k:profile[k] for k in ('color_primaries','color_transfer','color_matrix','color_range')},
                'loop':'human_review_required','mode':'real-tools'}

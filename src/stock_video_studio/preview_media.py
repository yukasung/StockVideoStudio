"""Existing FFprobe/FFmpeg full-decode adapter; no encoding or installation."""
from fractions import Fraction
import hashlib
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

from .blender import binding, reserve
from .configuration import ContractError, decode_json, require, encode_json
from .repository import now


def media_properties(report,expected):
    require(isinstance(report,dict) and isinstance(report.get('streams'),list),'Malformed media report.')
    streams=report['streams'];require(len(streams)==1 and streams[0].get('codec_type')=='video','One video stream and no audio/other streams required.')
    stream=streams[0]
    for key in ('width','height','codec_name','pix_fmt','sample_aspect_ratio','field_order'):
        expected_value={'codec_name':'h264','pix_fmt':'yuv420p','sample_aspect_ratio':'1:1','field_order':'progressive',
                        'width':expected['width'],'height':expected['height']}[key]
        require(stream.get(key)==expected_value,'Preview stream properties differ from the declared profile.')
    try:
        fps=Fraction(expected['fps_num'],expected['fps_den']);step=1/fps
        require(Fraction(stream['avg_frame_rate'])==fps and Fraction(stream['r_frame_rate'])==fps,'Preview FPS mismatch.')
        require(int(stream['nb_read_frames'])==expected['frames'],'Decoded frame count mismatch; diagnostic N+1 must not be delivered.')
        require('mp4' in report['format']['format_name'].split(','),'Expected an MP4 Preview.')
        duration=Fraction(stream.get('duration',report['format']['duration']))
        require(abs(duration-expected['frames']*step)<=step/10,'Preview duration mismatch.')
        timestamps=[Fraction(f['best_effort_timestamp_time']) for f in report['frames']]
        require(len(timestamps)==expected['frames'] and abs(timestamps[0])<=step/10,'Unexpected Preview frame timestamps.')
        require(all(abs((b-a)-step)<=Fraction(1,10000) for a,b in zip(timestamps,timestamps[1:])),
                'Variable/duplicate frame timestamps.')
    except (KeyError,ValueError,ZeroDivisionError,TypeError) as error:
        if isinstance(error,ContractError):raise
        raise ContractError('Incomplete/invalid media timing evidence.') from None
    return {'frames':expected['frames'],'fps_num':fps.numerator,'fps_den':fps.denominator,'duration':str(duration),
            'width':expected['width'],'height':expected['height'],'codec':'h264','pix_fmt':'yuv420p','timing_validated':True}


class FFmpegInspector:
    is_fixture=False
    def __init__(self,ws,*,ffmpeg='ffmpeg',ffprobe='ffprobe'):
        self.ws=ws;self.tools={}
        for key,value in (('ffmpeg',ffmpeg),('ffprobe',ffprobe)):
            path=Path(value).expanduser()
            if not path.is_absolute():path=Path(shutil.which(value) or ws.path(value))
            require(path.is_file(),'FFmpeg/FFprobe unavailable; no automatic installation.')
            self.tools[key]=path.resolve()

    def _run(self,name,args,prefix,tick):
        # No arguments supplied by asset metadata; only fixed arrays and guarded paths.
        log=prefix+'/'+name+'-'+uuid4().hex+'.log'
        with self.ws.path(log).open('xb') as errors:
            process=subprocess.Popen([str(self.tools[name]),*args],stdout=subprocess.PIPE if name=='ffprobe' else subprocess.DEVNULL,
                                     stderr=errors,stdin=subprocess.DEVNULL)
            import time
            started=time.monotonic()
            try:
                self.ws._create(prefix+'/process-'+uuid4().hex+'.json',encode_json({'pid':process.pid,'tool':name,'started_at':now()}))
                while True:
                    if tick:tick()
                    try:output,_=process.communicate(timeout=.2);break
                    except subprocess.TimeoutExpired:
                        if time.monotonic()-started>60:raise OSError('Media inspection deadline exceeded.')
                require(process.returncode==0,'Media tool failed; inspect retained local log.')
                return output
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:process.wait(timeout=5)
                    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)

    def inspect(self,video,prefix,expected,*,tick=None):
        reserve(self.ws,prefix);source=binding(self.ws,video)
        require(source['bytes']<=256*1024*1024,'Preview exceeds bounded input size.')
        identity={}
        for name,path in self.tools.items():
            hasher=hashlib.sha256()
            with path.open('rb') as incoming:
                for chunk in iter(lambda:incoming.read(1024*1024),b''):hasher.update(chunk)
            identity[name]=hasher.hexdigest()
        args=['-v','error','-protocol_whitelist','file,pipe','-count_frames','-show_streams','-show_format','-show_frames',
              '-show_entries','stream=codec_type,codec_name,pix_fmt,width,height,sample_aspect_ratio,field_order,avg_frame_rate,r_frame_rate,nb_read_frames,duration:format=format_name,duration:frame=best_effort_timestamp_time',
              '-of','json',str(self.ws.path(video))]
        raw=self._run('ffprobe',args,prefix,tick);require(len(raw)<=32*1024*1024,'Media report too large.')
        probe=decode_json(raw);properties=media_properties(probe,expected)
        self.ws._create(prefix+'/ffprobe.json',raw)
        pattern=prefix+'/frame-%06d.png'
        self._run('ffmpeg',['-nostdin','-v','error','-xerror','-protocol_whitelist','file,pipe','-i',str(self.ws.path(video)),
                           '-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough','-c:v','png','-pix_fmt','rgba',
                           '-start_number','1','-n',str(self.ws.path(pattern))],prefix,tick)
        frames=[prefix+f'/frame-{i:06d}.png' for i in range(1,expected['frames']+1)]
        require(len(list(self.ws.path(prefix).glob('frame-*.png')))==expected['frames'] and
                all(self.ws.path(p).is_file() for p in frames),'Full-decode sequence incomplete.')
        require(source==binding(self.ws,video),'Video changed during full decode.')
        return {'frames':frames,'properties':{**properties,'full_decode':True},'tools':identity,'source':source}

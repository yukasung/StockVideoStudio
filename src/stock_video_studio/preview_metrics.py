"""Versioned sample metrics and calibration evidence; never visual approval."""
import math
from statistics import median
from uuid import uuid4

from .blender import binding, verify, reserve
from .configuration import decode_json, digest, encode_json, fields, identifier, require, text
from .reference_image import decode_png, MAX_BYTES

METRIC='rgba-grid-mae-v001'
THRESHOLDS=('endpoint_mae','wrap_ratio','duplicate_epsilon','motion_floor','brightness_step','direction_cosine')
CONDITIONS=('blender_build','engine','view_transform','look','exposure','motion_blur','warmup_frames',
            'width','height','fps_num','fps_den','codec','pix_fmt')


def conditions(value):
    fields(value,CONDITIONS)
    for key in ('blender_build','engine','view_transform','look'):text(value[key])
    require(value['codec']=='h264' and value['pix_fmt']=='yuv420p','Initial Preview codec is H.264/yuv420p.')
    require(value['engine']=='eevee','Only Eevee preview conditions are enabled.')
    require((value['width'],value['height'])==(320,180) and type(value['width']) is int and type(value['height']) is int,
            'Initial metric preview is exactly 320x180; native still remains separate.')
    for key in ('fps_num','fps_den'):require(type(value[key]) is int and 1<=value[key]<=(32767 if key=='fps_num' else 1001),'Invalid rational FPS.')
    require(1<=value['fps_num']/value['fps_den']<=120,'Unsupported frame rate.')
    require(type(value['warmup_frames']) is int and value['warmup_frames']>=0 and type(value['motion_blur']) is bool,'Record temporal rendering conditions.')
    require(type(value['exposure']) in (int,float) and math.isfinite(value['exposure']),'Invalid exposure.')


def thresholds(value):
    fields(value,THRESHOLDS)
    for number in value.values():require(type(number) in (int,float) and math.isfinite(number),'Finite calibrated thresholds required.')
    for key in ('endpoint_mae','duplicate_epsilon','motion_floor','brightness_step'):require(0<=value[key]<=1,'Invalid normalized metric threshold.')
    require(value['wrap_ratio']>=1 and -1<=value['direction_cosine']<=1,'Invalid wrap/direction threshold.')


def profile_contract(value):
    from .configuration import version
    fields(value,('schema_version','id','version','metric','scope','conditions','thresholds'))
    require(type(value['schema_version']) is int and value['schema_version']==1 and value['metric']==METRIC,'Unsupported metric profile.')
    identifier(value['id']);version(value['version']);conditions(value['conditions']);thresholds(value['thresholds'])
    require(value['scope'] in ('fixtures','production'),'Declare calibration scope.')


def sample(ws,path):
    require(ws.path(path).stat().st_size<=MAX_BYTES,'Metric image exceeds bounded size.')
    info,rgba=decode_png(ws.read_bytes(path),include_pixels=True)
    require((info['width'],info['height'])==(320,180),'Metric frame size differs.')
    # Deterministic 32x18 grid, RGBA samples. No perceptual/color-managed claim.
    values=bytes(rgba[(y*10*320+x*10)*4+c] for y in range(18) for x in range(32) for c in range(4))
    brightness=sum(values[i] for i in range(len(values)) if i%4!=3)/(18*32*3*255)
    return values,brightness


def mae(a,b):return sum(abs(x-y) for x,y in zip(a,b))/(len(a)*255)


def cosine(a,b):
    left=sum(v*v for v in a);right=sum(v*v for v in b)
    return sum(x*y for x,y in zip(a,b))/math.sqrt(left*right) if left and right else None


def measure(ws,frames,endpoint,clip_kind,limits,*,tick=None):
    thresholds(limits)
    require(isinstance(frames,list) and 3<=len(frames)<=1800 and len(set(frames))==len(frames),'Expected unique delivered frames 1..N.')
    require(clip_kind in ('loop','start-end'),'Unknown clip kind.')
    require((endpoint is not None)==(clip_kind=='loop') and endpoint not in frames,'Loop diagnostic N+1 must be separate.')
    if tick:tick()
    first,first_b=sample(ws,frames[0]);previous=first;last_b=first_b;deltas=[];brightness=[];first_vector=None;last_vector=None
    for path in frames[1:]:
        if tick:tick()
        current,current_b=sample(ws,path);deltas.append(mae(previous,current));brightness.append(abs(current_b-last_b))
        vector=[b-a for a,b in zip(previous,current)]
        if first_vector is None:first_vector=vector
        last_vector=vector;previous=current;last_b=current_b
    result={'metric':METRIC,'frame_count':len(frames),'neighbor_median':median(deltas),
            'neighbor_deltas':deltas,'brightness_steps':brightness,'max_brightness_step':max(brightness),'technical':'pass','loop':'not_applicable','flags':[]}
    if clip_kind=='loop':
        if tick:tick()
        diagnostic,_=sample(ws,endpoint);end_error=mae(first,diagnostic);wrap=mae(previous,first)
        middle=median(deltas);ratio=wrap/max(middle,1e-12)
        wrap_vector=[a-b for a,b in zip(first,previous)]
        directions=[v for v in (cosine(last_vector,wrap_vector),cosine(wrap_vector,first_vector)) if v is not None]
        result.update(endpoint_mae=end_error,wrap_mae=wrap,wrap_ratio=ratio,min_direction_cosine=min(directions) if directions else None)
        if end_error>limits['endpoint_mae']:result['technical']='fail';result['flags'].append('periodic_endpoint_mismatch')
        if middle>limits['motion_floor'] and ratio>limits['wrap_ratio']:result['flags'].append('wrap_jump')
        if middle>limits['motion_floor'] and wrap<=limits['duplicate_epsilon']:result['flags'].append('possible_duplicate_endpoint_pause')
        if directions and middle>limits['motion_floor'] and min(directions)<limits['direction_cosine']:result['flags'].append('possible_direction_change')
        result['loop']='fail' if result['technical']=='fail' else 'review_required' if result['flags'] else 'metric_pass'
        result['max_brightness_step']=max(result['max_brightness_step'],abs(last_b-first_b))
    if result['max_brightness_step']>limits['brightness_step']:
        result['flags'].append('brightness_change')
        if clip_kind=='loop' and result['technical']!='fail':result['loop']='review_required'
    result['visual']='review_required'  # All actual video/reference judgments belong to human review.
    return result


class PreviewProfiles:
    def __init__(self,ws):self.ws=ws

    def propose(self,value,cases):
        profile_contract(value)
        require(isinstance(cases,list) and all(isinstance(case,dict) and isinstance(case.get('kind'),str) for case in cases) and {case['kind'] for case in cases}>={'good','endpoint-jump','duplicate-pause','flicker'},
                'Calibration needs known-good and deliberate failure cases.')
        from .backup import _copy
        records=[]
        with self.ws._writer():
            prefix=reserve(self.ws,'runtime/intake/preview-calibration/'+uuid4().hex)
            for index,case in enumerate(cases):
                fields(case,('kind','frames','endpoint','conditions','evidence'))
                text(case['evidence']);require(case['conditions']==value['conditions'],'Calibration conditions differ.')
                require(isinstance(case['frames'],list) and all(isinstance(p,str) for p in case['frames']) and len(case['frames'])==len(set(case['frames'])) and case['endpoint'] is not None
                        and case['endpoint'] not in case['frames'],'Calibration needs distinct delivered frames and a separate loop endpoint.')
                copied=[]
                for n,source in enumerate((*case['frames'],case['endpoint'])):
                    require(self.ws.path(source).stat().st_size<=MAX_BYTES,'Calibration image too large.')
                    target=f'{prefix}/evidence/{index:03d}/{n:06d}.png';item=binding(self.ws,source)
                    require(_copy(self.ws,source,self.ws,target)==(item['sha256'],item['bytes']),'Calibration source changed.')
                    copied.append(target)
                metrics=measure(self.ws,copied[:-1],copied[-1],'loop',value['thresholds'])
                if case['kind']=='good':require(metrics['technical']=='pass' and not metrics['flags'],'Known-good case fails selected thresholds.')
                elif case['kind']=='endpoint-jump':require(metrics['technical']=='fail','Threshold misses endpoint negative control.')
                elif case['kind']=='duplicate-pause':require('possible_duplicate_endpoint_pause' in metrics['flags'],'Threshold misses pause negative control.')
                elif case['kind']=='flicker':require('brightness_change' in metrics['flags'],'Threshold misses brightness negative control.')
                else:require(False,'Unknown calibration case.')
                records.append({**case,'frames':copied[:-1],'endpoint':copied[-1],
                                'files':[binding(self.ws,p) for p in copied],'metrics':metrics})
            path=prefix+'/proposal.json';self.ws._create(path,encode_json({'profile':value,'cases':records,'status':'review_required'}))
        return path

    def binding(self,path):
        record=decode_json(self.ws.read_bytes(path));fields(record,('profile','cases','status'))
        for case in record['cases']:
            for item in case['files']:verify(self.ws,item)
        return digest(encode_json({'proposal':binding(self.ws,path),'evidence':[item for case in record['cases'] for item in case['files']]}))

    def approve(self,path,*,actor,reason,confirmed_binding):
        text(actor);text(reason)
        with self.ws._writer():
            require(self.binding(path)==confirmed_binding,'Calibration evidence changed.')
            record=decode_json(self.ws.read_bytes(path));profile_contract(record['profile'])
            target_prefix='runtime/intake/preview-profile-versions/'+record['profile']['id']+'/'+record['profile']['version']
            require(not self.ws.path(target_prefix).exists(),'Profile ID/version already approved; propose a new version.')
            require({case['kind'] for case in record['cases']}>={'good','endpoint-jump','duplicate-pause','flicker'},'Incomplete calibration evidence.')
            for case in record['cases']:
                metrics=measure(self.ws,case['frames'],case['endpoint'],'loop',record['profile']['thresholds'])
                require(metrics==case['metrics'],'Calibration metrics do not match evidence.')
                checks={'good':metrics['technical']=='pass' and not metrics['flags'],
                        'endpoint-jump':metrics['technical']=='fail',
                        'duplicate-pause':'possible_duplicate_endpoint_pause' in metrics['flags'],
                        'flicker':'brightness_change' in metrics['flags']}
                require(checks.get(case['kind'],False),'Calibration case does not separate expected result.')
            receipt={'profile':record['profile'],'proposal':binding(self.ws,path),'binding':confirmed_binding,
                     'actor':actor,'reason':reason,'status':'approved'}
            reserve(self.ws,target_prefix);target=target_prefix+'/approved.json';self.ws._create(target,encode_json(receipt))
        return target

    def load(self,path):
        record=decode_json(self.ws.read_bytes(path));fields(record,('profile','proposal','binding','actor','reason','status'))
        profile_contract(record['profile'])
        require(path=='runtime/intake/preview-profile-versions/'+record['profile']['id']+'/'+record['profile']['version']+'/approved.json','Not a published immutable profile version.')
        require(record['status']=='approved','Profile calibration is not approved.')
        verify(self.ws,record['proposal']);require(self.binding(record['proposal']['path'])==record['binding'],'Calibration approval stale.')
        proposal=decode_json(self.ws.read_bytes(record['proposal']['path']))
        require(proposal['profile']==record['profile'],'Profile differs from reviewed calibration.')
        return record['profile']

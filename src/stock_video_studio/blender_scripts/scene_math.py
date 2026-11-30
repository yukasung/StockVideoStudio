"""Analytic phase contract shared by host tests and Blender's bundled Python."""
import math


def phase(frame, frames):
    if type(frames) is not int or frames<2:raise ValueError('Invalid frame count.')
    return ((frame-1)%frames)/frames


def value(frame,frames,motion):
    t=(frame-1)/frames
    if motion['kind']=='rotation-range':
        return motion['base']+motion['amplitude']*max(0.,min(1.,(frame-1)/(frames-1)))
    if motion['kind']=='rotation':return motion['base']+math.tau*motion['cycles']*t
    if motion['kind']=='oscillation':return motion['base']+motion['amplitude']*math.sin(math.tau*motion['cycles']*t)
    if motion['kind']=='reveal':
        t=max(0.,min(1.,(frame-1)/(frames-1)))
        return motion['base']+motion['amplitude']*(t*t*(3-2*t))
    raise ValueError('Unsupported analytic motion.')


def physical_state(frame,frames,motion):
    result=value(frame,frames,motion)
    return (round(math.cos(result),12),round(math.sin(result),12)) if motion['kind']=='rotation' else round(result,12)

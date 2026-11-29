"""Bounded PNG decode: 8-bit RGB/RGBA, non-interlaced, no external packages.

Other formats need a separately authorized conversion; filename changes do not decode.
Checks are structural, not visual/rights/feasibility judgments.
"""
import hashlib
import struct
import zlib
from .configuration import ContractError, require

MAX_BYTES=32*1024*1024
MAX_DIMENSION=4096


def decode_png(raw, *, include_pixels=False):
    require(len(raw)<=MAX_BYTES and raw.startswith(b'\x89PNG\r\n\x1a\n'),'Expected bounded PNG input.')
    offset=8;header=None;compressed=bytearray();ended=False;idat_closed=False;seen_idat=False
    while offset<len(raw):
        require(offset+12<=len(raw),'Truncated PNG chunk.')
        size=struct.unpack('>I',raw[offset:offset+4])[0];kind=raw[offset+4:offset+8]
        require(size<=MAX_BYTES and offset+12+size<=len(raw),'Invalid PNG chunk length.')
        data=raw[offset+8:offset+8+size]
        crc=struct.unpack('>I',raw[offset+8+size:offset+12+size])[0]
        require(zlib.crc32(kind+data)&0xffffffff==crc,'PNG CRC mismatch.')
        require(all(65<=c<=90 or 97<=c<=122 for c in kind) and not kind[2]&32,'Invalid PNG chunk type.')
        require(kind not in (b'acTL',b'fcTL',b'fdAT'),'Animated PNG is not a standalone reference still.')
        offset+=size+12
        require(header is not None or kind==b'IHDR','PNG must start with IHDR.')
        if kind==b'IHDR':
            require(header is None and len(data)==13,'Invalid PNG header.')
            width,height,depth,color,compression,filtering,interlace=struct.unpack('>IIBBBBB',data)
            require(320<=width<=MAX_DIMENSION and 180<=height<=MAX_DIMENSION,'Reference dimensions out of bounds.')
            require(abs(width/height-16/9)<=0.02,'MVP reference requires 16:9.')
            require((depth,color,compression,filtering,interlace) in ((8,2,0,0,0),(8,6,0,0,0)),
                    'Only non-interlaced 8-bit RGB/RGBA PNG is supported.')
            header=(width,height,3 if color==2 else 4)
        elif kind==b'IDAT':
            require(not idat_closed,'Nonconsecutive PNG image data.')
            compressed.extend(data);seen_idat=True
        elif kind==b'IEND':
            require(size==0 and seen_idat and offset==len(raw),'Invalid PNG ending.')
            ended=True;break
        elif kind==b'tRNS':
            require(False,'PNG transparency metadata requires external normalization.')
        else:
            require(kind!=b'PLTE' and not (kind[0]&32)==0,'Unsupported PNG critical chunk.')
            if seen_idat:idat_closed=True
    require(ended and header is not None,'Incomplete PNG.')
    width,height,channels=header;stride=width*channels;expected=(stride+1)*height
    try:
        decoder=zlib.decompressobj();pixels=decoder.decompress(bytes(compressed),expected+1)
    except zlib.error:
        raise ContractError('PNG decompression failed.') from None
    require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and len(pixels)==expected,
            'PNG decoded size/stream mismatch.')
    decoded=bytearray() if include_pixels else None
    previous=bytearray(stride);h=hashlib.sha256(struct.pack('>II',width,height))
    for y in range(height):
        start=y*(stride+1);mode=pixels[start];require(mode<=4,'Invalid PNG row filter.')
        row=bytearray(pixels[start+1:start+1+stride])
        if mode:
            for x in range(stride):
                left=row[x-channels] if x>=channels else 0;up=previous[x]
                upper_left=previous[x-channels] if x>=channels else 0
                if mode==1:predict=left
                elif mode==2:predict=up
                elif mode==3:predict=(left+up)//2
                elif mode==4:
                    p=left+up-upper_left;a=abs(p-left);b=abs(p-up);c=abs(p-upper_left)
                    predict=left if a<=b and a<=c else up if b<=c else upper_left
                else:predict=0
                row[x]=(row[x]+predict)&255
        if channels==4:
            h.update(row)
            if decoded is not None:decoded.extend(row)
        else:
            rgba=bytearray(width*4)
            rgba[0::4]=row[0::3];rgba[1::4]=row[1::3];rgba[2::4]=row[2::3];rgba[3::4]=b'\xff'*width
            h.update(rgba)
            if decoded is not None:decoded.extend(rgba)
        previous=row
    info={'format':'png','width':width,'height':height,'pixel_sha256':h.hexdigest(),
            'decoder':'png-rgb8-v1','technical_valid':True}

    return (info,bytes(decoded)) if include_pixels else info


def inspect_png(raw):
    return decode_png(raw)

"""Build four monochrome TrueType glyphs for two 2-cell terminal icons.

Coordinates are in a 14 x 12 grid with the origin at the top left. The two
halves of each icon meet at x=7. There are no third-party font dependencies.
"""
from pathlib import Path
from struct import pack, unpack
import sys

FAMILY = 'Herdr App Icons'
FIRST = 0xF8B0

# A point with a third value of 0 is a quadratic control point.
def mascot():
    body = [(7,2),(7,9),(6,9),(6,11),(5,11),(5,9),(4,9),(4,11),
            (3,11),(3,9),(2,9),(2,7),(1,7),(1,5),(2,5),(2,2)]
    eye = [(4,4),(4,6),(5,6),(5,4)]
    left = [body, eye]
    return left, [[(7-x,y) for x,y in reversed(path)] for path in left]

def cloud():
    left = [(7,1.3),(5,-.1,0),(3.5,2.6),(0,3.2,0),(1.7,7),
            (1.1,10.3,0),(4.2,10.2),(5.6,11.8,0),(7,10.7)]
    right = [(0,10.7),(2.5,12,0),(3.6,9.6),(7.5,8.6,0),(5.5,4.5),
             (5.8,1,0),(2.8,1.5),(1.7,.3,0),(0,1.3)]
    prompt = [(3,4),(4,3.25),(6.35,6),(4,8.75),(3,8),(4.65,6)]
    line = [(0,7.15),(3.6,7.15),(3.6,8.45),(0,8.45)]
    # Clockwise outer contours in font coordinates, counterclockwise holes.
    return ([left[::-1],prompt[::-1]], [right[::-1],line[::-1]])

def be(fmt,*values):
    return pack('>'+fmt,*values)

def pad(data):
    return data + bytes(-len(data)%4)

def checksum(data):
    data = pad(data)
    return sum(unpack('>'+str(len(data)//4)+'I',data)) & 0xffffffff

def glyph(paths):
    ends, flags, dx, dy = [], [], [], []
    x=y=0
    for path in paths:
        for point in path:
            a,b=round(point[0]*100),round((10-point[1])*100)
            dx.append(a-x)
            dy.append(b-y)
            flags.append(1 if len(point)==2 else point[2])
            x,y=a,b
        ends.append(len(flags)-1)
    xx=[round(p[0]*100) for path in paths for p in path]
    yy=[round((10-p[1])*100) for path in paths for p in path]
    header=be('5h',len(paths),min(xx),min(yy),max(xx),max(yy))
    return pad(header+be('H'*len(ends)+'H',*ends,0)+bytes(flags)
               +be('h'*(2*len(flags)),*dx,*dy)),min(xx)

def names():
    records,strings=b'',b''
    for i,s in [(1,FAMILY),(2,'Regular'),(3,FAMILY+' 1.0'),(4,FAMILY),
                (5,'Version 1.0'),(6,'HerdrAppIcons')]:
        data=s.encode('utf-16be')
        records+=be('6H',3,1,0x409,i,len(data),len(strings))
        strings+=data
    return be('3H',0,6,6+len(records))+records+strings

def build():
    # Empty .notdef followed by two halves each of Claude Code and Codex.
    glyf=b''
    offsets=[0,0]
    metrics=be('Hh',700,0)
    for paths in (*mascot(),*cloud()):
        data,lsb=glyph(paths)
        glyf+=data
        offsets.append(len(glyf))
        metrics+=be('Hh',700,lsb)
    cmap=be('7H',4,32,0,4,4,1,0)+be('9H',FIRST+3,65535,0,FIRST,65535,
                                     (1-FIRST)&65535,1,0,0)
    tables={
        'head':be('4I2H2Q4h3H2h',65536,65536,0,0x5f0f3cf5,3,1200,
                  3800000000,3800000000,0,-200,750,1010,0,8,2,1,0),
        'hhea':be('I3hH11hH',65536,1010,-200,0,700,0,-50,750,1,0,0,0,0,0,0,0,5),
        'maxp':be('I14H',65536,5,64,4,0,0,1,0,0,0,0,0,0,0,0),
        'loca':be('6I',*offsets),'glyf':glyf,'hmtx':metrics,'name':names(),
        'cmap':be('4HI',0,1,3,1,12)+cmap,
        'post':be('IIhh5I',0x30000,0,-100,50,1,0,0,0,0),
        'OS/2':be('Hh3H',0,700,400,5,0)+bytes(32)+be('4I',0,1<<28,0,0)+
               b'NONE'+be('3H3h2H',64,FIRST,FIRST+3,1010,-200,0,1010,200)
    }
    directory=be('I4H',65536,10,128,3,32)
    payload=b''
    for name,blob in sorted(tables.items()):
        offset=172+len(payload)
        if name=='head': adjust=offset+8
        directory+=be('4s3I',name.encode(),checksum(blob),offset,len(blob))
        payload+=pad(blob)
    font=directory+payload
    return font[:adjust]+be('I',(0xb1b0afba-checksum(font))&0xffffffff)+font[adjust+4:]

if __name__=='__main__':
    Path(sys.argv[1]).write_bytes(build())

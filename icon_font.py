"""Create a two-cell TrueType icon font from local Omarchy SVG templates.

librsvg normalises the SVG paths to absolute Cairo commands. Flatten curves
to subpixel precision and clip each contour on the shared cell boundary.
Only the local installation needs the resulting font.
"""
from pathlib import Path
from struct import pack, unpack
from xml.etree import ElementTree as ET
import re
import subprocess
import sys

FAMILY = 'Herdr App Icons'
FIRST = 0xE959
ASSETS = Path('/usr/share/omarchy/icons/papercraft')
# Stable order. Missing optional assets retain their reserved slots.
AGENTS = ('claude','codex','grok','pi','opencode','cursor','omp','kimi',
          'antigravity','amp','copilot','crush','devin','deepseek','freebuff',
          'kilo','minimax','muse','ori','qwen')
FILES = {'deepseek':'dsh','cursor':'cursor-agent','antigravity':'agy','minimax':'mcode'}

def pair(index):
    start=FIRST+2*index
    return chr(start)+chr(start+1)

def mascot():
    # Block silhouette adapted from the three-line Claude Code CLI mascot.
    # The Omarchy Claude SVG would show the company spark instead.
    body=[(8,2),(8,10),(7,10),(7,12),(6,12),(6,10),(5,10),(5,12),
          (4,12),(4,10),(3,10),(3,8),(1,8),(1,6),(3,6),(3,2)]
    eye=[(4,4),(4,6),(5,6),(5,4)]
    left=[body,eye]
    return left,[[(8-x,y) for x,y in reversed(path)] for path in left]

def cubic(a,b,c,d):
    # De Casteljau subdivision in the SVG's 512-unit coordinate system.
    if max(abs(a-2*b+c),abs(b-2*c+d)) < 0.7:
        yield d
        return
    ab,bc,cd=(a+b)/2,(b+c)/2,(c+d)/2
    e,f=(ab+bc)/2,(bc+cd)/2
    mid=(e+f)/2
    yield from cubic(a,ab,e,mid)
    yield from cubic(mid,f,cd,d)

def contours(path):
    tokens=iter(path.split())
    def point():
        return complex(float(next(tokens)),float(next(tokens)))
    current=[]
    for op in tokens:
        if op=='M':
            if len(current)>2: yield current
            current=[point()]
        elif op=='L':
            current.append(point())
        elif op=='C':
            current.extend(cubic(current[-1],point(),point(),point()))
        elif op=='Z':
            if len(current)>2: yield current
            current=[]
        else:
            raise ValueError(f'Unsupported librsvg command {op}')
    if len(current)>2: yield current

def area(path):
    return sum((a.conjugate()*b).imag for a,b in zip(path,path[1:]+path[:1]))

def inside(p,path):
    hits=0
    for a,b in zip(path,path[1:]+path[:1]):
        if (a.imag>p.imag)!=(b.imag>p.imag):
            x=a.real+(b.real-a.real)*(p.imag-a.imag)/(b.imag-a.imag)
            hits+=x>p.real
    return hits%2

def split(paths,right):
    result=[]
    for path in paths:
        out=[]
        for a,b in zip(path[-1:]+path[:-1],path):
            if (a.real<8)!=(b.real<8):
                out.append(complex(8,a.imag+(8-a.real)*(b.imag-a.imag)/(b.real-a.real)))
            if (b.real>=8)==right or b.real==8: out.append(b)
        if abs(area(out))<0.0001: continue
        pts=[]
        for z in out:
            pt=(round(z.real-8*right,2),round(z.imag,2))
            if not pts or pt!=pts[-1]: pts.append(pt)
        if pts[-1]==pts[0]: pts.pop()
        if len(pts)>=3: result.append(pts)
    if not result: raise ValueError('Empty icon half')
    return result

def svg_icon(agent,source):
    svg=re.sub(r'\{\{\s*icon_\w+\s*\}\}', '#fff', source.read_text())
    xml=subprocess.run(['rsvg-convert','-f','svg'],input=svg.encode(),
                       stdout=subprocess.PIPE,check=True,timeout=10).stdout
    shapes=ET.fromstring(xml).findall('.//{*}path')
    if len(shapes)!=1 or 'transform' in shapes[0].attrib:
        raise ValueError(f'Unexpected SVG layout for {agent}')
    paths=list(contours(shapes[0].attrib['d']))
    if shapes[0].get('fill-rule')=='evenodd':
        for path in paths:
            holes=sum(inside(path[0],p) for p in paths if p is not path)%2
            if (area(path)<0)!=bool(holes): path.reverse()
    points=[p for path in paths for p in path]
    xs=[p.real for p in points]
    ys=[p.imag for p in points]
    mid=complex((min(xs)+max(xs))/2,(min(ys)+max(ys))/2)
    size={'pi':12,'opencode':14,'grok':14,'codex':14}.get(agent,13)
    scale=size/max(max(xs)-min(xs),max(ys)-min(ys))
    paths=[[complex(8,7)+(p-mid)*scale for p in path] for path in paths]
    # Optical adjustments at 16 pixels. Keep the original outer silhouette.
    if agent=='opencode':
        # Join the two rectangles at the cut so no opposing vertical edges
        # coincide. Some FreeType modes render those as a one-pixel seam.
        if len(paths)==2 and all(len(p)==4 for p in paths):
            outer,inner=sorted(paths,key=lambda p:abs(area(p)),reverse=True)
            def bounds(points):
                xs=[round(p.real) for p in points]
                ys=[round(p.imag) for p in points]
                return min(xs),min(ys),max(ys)
            x,y,b=bounds(outer)
            u,v,w=bounds(inner)
            left=[(8,y),(8,v),(u,v),(u,w),(8,w),(8,b),(x,b),(x,y)]
            return [left],[[(8-a,c) for a,c in reversed(left)]]
    if agent=='codex':
        for i,path in enumerate(paths):
            if abs(area(path))>60: continue
            # Widen the chevron and align the underline with the pixel grid.
            if max(p.real for p in path)<8:
                paths[i]=[complex(5.1+(p.real-5.38)*1.58,7+(p.imag-7)*1.12) for p in path]
            else:
                paths[i]=[complex(8.6+(p.real-8)*1.09,9.5+(p.imag-9)*1.48) for p in path]
    return split(paths,False),split(paths,True)

def artwork(root=ASSETS):
    for agent in AGENTS:
        if agent=='claude':
            yield mascot()
            continue
        filename=FILES.get(agent,agent)
        path=root/f'omarchy-agent-{filename}-logo.svg.tpl'
        if not path.exists():
            if agent in ('codex','pi','opencode','grok'):
                raise FileNotFoundError(f'Omarchy icon template required: {path}')
            yield ([],[])
        else:
            yield svg_icon(agent,path)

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
            a,b=round(point[0]*100),round((12-point[1])*100)
            dx.append(a-x)
            dy.append(b-y)
            flags.append(1 if len(point)==2 else point[2])
            x,y=a,b
        ends.append(len(flags)-1)
    xx=[round(p[0]*100) for path in paths for p in path]
    yy=[round((12-p[1])*100) for path in paths for p in path]
    header=be('5h',len(paths),min(xx),min(yy),max(xx),max(yy))
    return pad(header+be('H'*len(ends)+'H',*ends,0)+bytes(flags)
               +be('h'*(2*len(flags)),*dx,*dy)),min(xx)

def names():
    records,strings=b'',b''
    for i,s in [(1,FAMILY),(2,'Regular'),(3,FAMILY+' 2.0'),(4,FAMILY),
                (5,'Version 2.0'),(6,'HerdrAppIcons')]:
        data=s.encode('utf-16be')
        records+=be('6H',3,1,0x409,i,len(data),len(strings))
        strings+=data
    return be('3H',0,6,6+len(records))+records+strings

def build(icons=None):
    icons=list(artwork() if icons is None else icons)
    count=1+2*len(icons)
    last=FIRST+count-2
    glyf=b''
    offsets=[0,0]
    metrics=be('Hh',800,0)
    for paths in (half for icon in icons for half in icon):
        data,lsb=glyph(paths) if paths else (b'',0)
        glyf+=data
        offsets.append(len(glyf))
        metrics+=be('Hh',800,lsb)
    cmap=be('7H',4,32,0,4,4,1,0)+be('9H',last,65535,0,FIRST,65535,
                                     (1-FIRST)&65535,1,0,0)
    tables={
        'head':be('4I2H2Q4h3H2h',65536,131072,0,0x5f0f3cf5,3,1333,
                  3800000000,3800000000,0,-200,800,1200,0,8,2,1,0),
        'hhea':be('I3hH11hH',65536,1200,-200,0,800,0,0,800,1,0,0,0,0,0,0,0,count),
        'maxp':be('I14H',65536,count,8192,256,0,0,1,0,0,0,0,0,0,0,0),
        'loca':be('I'*len(offsets),*offsets),'glyf':glyf,'hmtx':metrics,'name':names(),
        'cmap':be('4HI',0,1,3,1,12)+cmap,
        'post':be('IIhh5I',0x30000,0,-100,50,1,0,0,0,0),
        'OS/2':be('Hh3H',0,800,400,5,0)+bytes(32)+be('4I',0,1<<28,0,0)+
               b'NONE'+be('3H3h2H',64,FIRST,last,1200,-200,0,1200,200)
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
    icons=list(artwork())
    Path(sys.argv[1]).write_bytes(build(icons))
    if len(sys.argv)>2:
        import json
        mapping={AGENTS[i]:pair(i) for i,icon in enumerate(icons) if all(icon)}
        Path(sys.argv[2]).write_text(json.dumps(mapping,sort_keys=True))

#!/usr/bin/env python3
"""Render public continuity data with a synthetic raster for browser feedback QA."""
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from render_dashboard import render

def build(output):
    output=Path(output);output.mkdir(exist_ok=False)
    width,height=640,360
    def chunk(kind,data):return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
    rows=b''.join(b'\0'+b''.join(bytes((35,110,104) if 60<x<220 and 60<y<120 else (238,243,241)) for x in range(width)) for y in range(height))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
    (output/'panel.png').write_bytes(png)
    base=ROOT/'evals/continuity'
    registry=json.loads((base/'revision.json').read_text());context=json.loads((base/'context.json').read_text());decisions=json.loads((base/'decisions.json').read_text())
    context['evidence_assets']={'AS-01':[{'id':'synthetic-panel','kind':'screenshot','src':'panel.png','caption':'Synthetic panel','alt':'Synthetic location-selection test image; not application evidence'}]}
    (output/'dashboard.html').write_text(render(registry,context,decisions,output/'context.json'),encoding='utf-8')
    return output/'dashboard.html'

if __name__=='__main__':print(build(sys.argv[1]))

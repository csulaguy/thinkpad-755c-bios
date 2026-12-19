#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import sys,zlib,struct,glob
fs=sorted(glob.glob(sys.argv[1]+'_*.ppm'))[:int(sys.argv[3]) if len(sys.argv)>3 else 12]
def load(f):
    d=open(f,'rb').read(); p=d.split(b'\n',3); w,h=map(int,p[1].split()); return w,h,p[3]
W,H,cols=213,160,4; rows=(len(fs)+cols-1)//cols
out=bytearray(W*cols*H*rows*3)
for i,f in enumerate(fs):
    w,h,px=load(f); cx,cy=(i%cols)*W,(i//cols)*H
    for y in range(H):
        for x in range(W):
            s=((y*3)*w+x*3)*3; d=((cy+y)*W*cols+cx+x)*3; out[d:d+3]=px[s:s+3]
w,h=W*cols,H*rows
raw=b''.join(b'\0'+out[y*w*3:(y+1)*w*3] for y in range(h))
def ch(t,b): return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
open(sys.argv[2],'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
print(len(fs),'frames')

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# press keys, then sample EIP + take screenshots during the animation
import socket,sys,time,re,collections
s=socket.socket(socket.AF_UNIX); s.connect('mon.sock'); s.settimeout(0.2)
def cmd(c):
    s.send((c+'\n').encode()); out=b''
    t=time.time()
    while time.time()-t<0.25:
        try: out+=s.recv(65536)
        except socket.timeout: pass
    return out.decode(errors='replace')
cmd('')
for k in sys.argv[2].split(','): cmd('sendkey '+k); time.sleep(0.15)
eips=collections.Counter(); shots=0; t0=time.time()
while time.time()-t0<float(sys.argv[3]):
    r=cmd('info registers')
    m=re.search(r'EIP=([0-9a-f]+)',r); c=re.search(r'CS =([0-9a-f]+)',r)
    if m and c: eips[c.group(1)+':'+m.group(1)[-4:]]+=1
    if shots<int(sys.argv[4]) and (time.time()-t0)>shots*0.5:
        cmd(f'screendump {sys.argv[1]}_{shots}.ppm'); shots+=1
for k,v in eips.most_common(15): print(k,v)

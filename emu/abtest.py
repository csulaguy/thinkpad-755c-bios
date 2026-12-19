#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# boot Setup from a floppy, open Restart, time Enter -> "OK ?" screen
import socket,subprocess,sys,time,os
img,blob=sys.argv[1],sys.argv[2]
b=open('boot.bin','rb').read(); a=open(blob,'rb').read()
fl=bytearray(1474560); fl[0:512]=b; fl[512:512+len(a)]=a; open(img,'wb').write(fl)
sock=f'{img}.sock'
if os.path.exists(sock): os.unlink(sock)
p=subprocess.Popen(['qemu-system-i386','-cpu','486','-m','16','-drive',f'file={img},if=floppy,format=raw','-boot','a','-display','none','-monitor',f'unix:{sock},server,nowait'])
time.sleep(3)
s=socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.02)
def send(c):
    s.send((c+'\n').encode())
    try:
        while s.recv(65536): pass
    except socket.timeout: pass
def pix(x,y):
    f=f'{img}.ppm'; send(f'screendump {f}'); time.sleep(0.02)
    d=open(f,'rb').read(); q=d.split(b'\n',3); w=int(q[1].split()[0]); return q[3][(y*w+x)*3:(y*w+x)*3+3]
send(''); time.sleep(3)
for k in ['right']*5: send('sendkey '+k); time.sleep(0.2)
time.sleep(1)
ref=pix(100,300)   # inside Restart icon on the menu
t0=time.time(); send('sendkey ret')
# wait for the OK? screen: the OK button frame (black pixel) at (32,432)
while time.time()-t0<10:
    if pix(32,432)==b'\0\0\0': break
print(f"{blob}: Enter -> OK? screen in {time.time()-t0:.2f} s")
p.kill()

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# boot Setup, then for a list of actions count delay units (1000:C81A passes, ~48 ms each on a real 755)
import socket,subprocess,sys,time,os,re
img,blob=sys.argv[1],sys.argv[2]
b=open('boot.bin','rb').read(); a=open(blob,'rb').read()
fl=bytearray(1474560); fl[0:512]=b; fl[512:512+len(a)]=a; open(img,'wb').write(fl)
sock=f'{img}.sock'; log=f'{img}.log'
if os.path.exists(sock): os.unlink(sock)
p=subprocess.Popen(['qemu-system-i386','-cpu','486','-m','16','-drive',f'file={img},if=floppy,format=raw','-boot','a','-display','none','-monitor',f'unix:{sock},server,nowait'])
time.sleep(3)
s=socket.socket(socket.AF_UNIX); s.connect(sock); s.settimeout(0.05)
def send(c):
    s.send((c+'\n').encode())
    try:
        while s.recv(65536): pass
    except socket.timeout: pass
send(''); time.sleep(3)
def measure(name, keys, wait=2.5):
    if os.path.exists(log): os.unlink(log)
    send(f'logfile {log}'); send('log exec,nochain')
    for k in keys: send('sendkey '+k); time.sleep(0.3)
    time.sleep(wait); send('log none'); time.sleep(0.3)
    n=0; t=0
    with open(log,errors='replace') as f:
        for line in f:
            if "/000000000001c81a/" in line: n+=1
            if "/000000000001c804/" in line: t+=1
    print(f"  {name:28s} {n:4d} units = {n*0.048:5.2f} s + {t} tick waits (<=55 ms each)")
print(blob)
measure('Enter on Config', ['ret'])
measure('Esc back to menu', ['esc'])
for k in ['right']*5: send('sendkey '+k); time.sleep(0.2)
measure('Enter on Restart', ['ret'])
measure('Esc back', ['esc'])
for k in ['left']: send('sendkey '+k); time.sleep(0.2)
measure('Enter on Test', ['ret'], 4)
p.kill()

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import socket,sys,time
s=socket.socket(socket.AF_UNIX); s.connect('mon.sock'); s.settimeout(0.05)
def send(c):
    s.send((c+'\n').encode())
    try:
        while s.recv(65536): pass
    except socket.timeout: pass
send('')
for k in sys.argv[2].split(','):
    if k: send('sendkey '+k); time.sleep(0.1)
for i in range(int(sys.argv[3])):
    send(f'screendump {sys.argv[1]}_{i:02d}.ppm'); time.sleep(float(sys.argv[4]))

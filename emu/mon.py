#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# send commands to QEMU HMP monitor socket
import socket,sys,time
s=socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.settimeout(1)
def rd():
    out=b''
    try:
        while True:
            c=s.recv(65536)
            if not c: break
            out+=c
    except socket.timeout: pass
    return out.decode(errors='replace')
rd()
for cmd in sys.argv[2:]:
    if cmd.startswith('sleep:'): time.sleep(float(cmd[6:])); continue
    s.send((cmd+'\n').encode()); time.sleep(0.3); print(rd())

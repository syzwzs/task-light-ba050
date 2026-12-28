"""Decode the delivered movie and sequence and compare the moved-project rerenders.
Usage from task_light: python -B 08_preview/verify_media.py
Use Python 3 with numpy and opencv-python. This program does not modify the files.
"""
from pathlib import Path
from hashlib import sha256
import cv2, numpy as np, struct, sys, csv, json
root=Path(__file__).resolve().parents[1]
def png(p):
    data=p.read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n' and data[-8:-4]==b'IEND',p.name
    assert struct.unpack('>IIBB',data[16:26])==(1920,1080,16,2),p.name
    assert b'tEXtFile\x00' not in data and b'iTXtFile\x00' not in data
    a=cv2.imdecode(np.frombuffer(data,dtype=np.uint8),cv2.IMREAD_UNCHANGED)
    assert a.shape==(1080,1920,3) and a.dtype==np.uint16,p.name
    return a
frames=sorted((root/'04_render/shot01').glob('*.png'))
assert [p.name for p in frames]==['frame_%04d.png'%n for n in range(1,241)]
def open_clip(rel,w,h):
    cap=cv2.VideoCapture(str(root/rel))
    assert cap.isOpened()
    assert (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))==(w,h)
    assert cap.get(cv2.CAP_PROP_FPS)==24 and int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==240
    return cap
print('runtime:',sys.version.split()[0],'OpenCV',cv2.__version__,'NumPy',np.__version__)
big=open_clip('07_output/task_light.mp4',1920,1080)
small=open_clip('08_preview/shot01.mp4',960,540)
seen=set();errors=[];movement=[];mini_errors=[];prev=None
for i,p in enumerate(frames,start=1):
    a=png(p)
    seen.add(sha256(memoryview(a)).digest())
    ok,b=big.read();valid,c=small.read()
    assert ok and valid and b.shape==(1080,1920,3) and c.shape==(540,960,3)
    if prev is not None:movement.append(float(cv2.absdiff(b,prev).mean()))
    prev=b
    # Compare sampled decoded pixels in BGR, allowing for 4:2:0 conversion.
    errors.append(float(np.abs(a[::6,::6].astype('float32')/257-b[::6,::6]).mean()))
    mini_errors.append(float(np.abs(a[::8,::8].astype('float32')/257-c[::4,::4]).mean()))
    if i in (1,120,240):
        test=png(root/'08_preview/rerender'/p.name)
        delta=cv2.absdiff(a,test)
        mae=float(np.mean(delta))/257
        p99=float(np.percentile(delta,99))/257
        print('rerender %03d | MAE %.4f | p99 %.4f in 8-bit units'%(i,mae,p99))
        assert mae<.65 and p99<4
assert len(seen)==240
assert not big.read()[0]and not small.read()[0]
big.release();small.release()
assert min(movement)>0.015 and max(movement)<16
print('sequence: 240 unique RGB16 PNGs at 1920x1080, frames 0001-0240')
print('H.264 main and preview decoded | 240 frames each, 24 fps, 10.000 s')
print('largest per-frame sample MAE vs source | main %.3f/255 | preview %.3f/255'%(max(errors),max(mini_errors)))
print('adjacent frame mean absolute difference | %.3f to %.3f /255'%(min(movement),max(movement)))
assert max(errors)<6 and max(mini_errors)<8
for f in [48,72,120,144,156,192,240]:
    files=[root/'08_preview/lighting'/('%s_%04d.png'%(prefix,f))for prefix in ['on','off']]
    a,b=[cv2.imdecode(np.fromfile(fn,dtype='uint8'),1).astype('float32')for fn in files]
    assert a.shape==b.shape==(540,960,3)
    changed=np.mean(a[370:]-b[370:],axis=2)>16
    assert changed.sum()>25000
    rgb=a[370:][changed].mean(axis=0)[::-1]
    if f==120:assert rgb[2]>rgb[0]+10
    if f==240:assert rgb[0]>rgb[2]+10
    if f in (120,240):print('light %03d | affected pixels %d | mean RGB %.1f %.1f %.1f'%(f,changed.sum(),*rgb))
print('MEDIA PASS')

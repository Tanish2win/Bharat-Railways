"""Generate a clearly synthetic rail-like bench image and short test video."""
from pathlib import Path
import cv2
import numpy as np
OUT=Path(__file__).resolve().parents[1]/"samples"
OUT.mkdir(exist_ok=True)
rng=np.random.default_rng(719)
h,w=720,1100
base=rng.normal(94,19,(h,w)).clip(0,255).astype("uint8")
im=cv2.cvtColor(base,cv2.COLOR_GRAY2BGR)
for _ in range(2000):
    x=int(rng.integers(0,w)); y=int(rng.integers(0,h)); a=int(rng.integers(5,16)); c=int(rng.integers(70,130))
    cv2.circle(im,(x,y),a,(c,c,c),-1)
for y in range(26,h,130):
    cv2.rectangle(im,(110,y),(990,y+39),(121,128,131),-1)
    cv2.rectangle(im,(110,y+34),(990,y+39),(68,77,84),-1)
for x in [235,690]:
    cv2.rectangle(im,(x-16,0),(x+177,h),(49,55,62),-1)
    cv2.rectangle(im,(x,0),(x+172,h),(163,173,180),-1)
    for dx in range(173):
        light=150+int(55*np.sin(np.pi*dx/172))
        cv2.line(im,(x+dx,0),(x+dx,h),(light,light+4,light+7),1)
    # Fine controlled texture ensures demonstrator quality gate sees local detail.
    patch=im[:,x:x+173].astype(np.int16)
    patch+=rng.normal(0,4,patch.shape[:2]).astype(np.int16)[:,:,None]
    im[:,x:x+173]=np.clip(patch,0,255).astype(np.uint8)
    for y in range(45,h,130):
        cv2.rectangle(im,(x-25,y-8),(x-5,y+8),(36,43,49),-1)
        cv2.rectangle(im,(x+178,y-8),(x+198,y+8),(36,43,49),-1)
# These are intentionally painted elongated dark marks, not cracks.
cv2.line(im,(275,237),(357,351),(43,49,52),4,cv2.LINE_AA)
cv2.line(im,(736,420),(825,446),(39,47,52),4,cv2.LINE_AA)
cv2.line(im,(790,163),(778,210),(68,71,77),3,cv2.LINE_AA)
cv2.rectangle(im,(12,12),(428,40),(20,35,46),-1)
cv2.putText(im,"SYNTHETIC TEST TARGET - NOT FIELD DATA",(20,31),cv2.FONT_HERSHEY_SIMPLEX,.49,(230,235,239),1,cv2.LINE_AA)
cv2.imwrite(str(OUT/"synthetic-bench.jpg"),im,[cv2.IMWRITE_JPEG_QUALITY,95])
vid=cv2.VideoWriter(str(OUT/"synthetic-bench.mp4"),cv2.VideoWriter_fourcc(*"mp4v"),12,(w,h))
if vid.isOpened():
    for n in range(36):
        transformed=cv2.warpAffine(im,np.float32([[1,0,0],[0,1,(n-18)*1.4]]),(w,h),borderMode=cv2.BORDER_REFLECT)
        vid.write(transformed)
    vid.release()

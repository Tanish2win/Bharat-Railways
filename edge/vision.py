"""Pixel-derived visual screening only; never a track-safety determination."""
import os
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "16000000")
import cv2
import numpy as np
import base64, hashlib, time, math
from datetime import datetime, timezone

VERSION = "5.0.0"
DEFAULT_ROIS = [[.22,.10,.15,.8],[.63,.10,.15,.8]]
MAX_IMAGE_BYTES = 7_000_000

def decode_image(raw):
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Image must be nonempty and under 7 MB.")
    if not (raw.startswith(b"\xff\xd8") or raw.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValueError("Only decoded JPEG and PNG inputs are accepted.")
    try:
        im = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as e:
        raise ValueError("Image decoder rejected this input.") from e
    if im is None or im.shape[0]<64 or im.shape[1]<64 or im.shape[0]*im.shape[1]>16_000_000:
        raise ValueError("Image must be decodable, at least 64×64, and no more than 16 megapixels.")
    return im

def encode_image(im, quality=90):
    ok, data = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY,quality])
    if not ok:
        raise ValueError("Unable to encode result.")
    return data.tobytes()

def roi_bounds(roi, w,h):
    if not isinstance(roi,(list,tuple)) or len(roi)!=4:
        raise ValueError("ROI must contain four normalized numbers [x,y,width,height].")
    if not all(isinstance(k,(int,float)) and not isinstance(k,bool) and math.isfinite(k) for k in roi):
        raise ValueError("ROI values must be finite numbers.")
    x,y,a,b=roi
    if min(x,y)<0 or min(a,b)<=0 or x+a>1.000001 or y+b>1.000001:
        raise ValueError("ROI must lie inside the image.")
    x1,y1 = max(0,round(x*w)),max(0,round(y*h))
    x2,y2 = min(w,round((x+a)*w)),min(h,round((y+b)*h))
    if x2-x1<16 or y2-y1<16:
        raise ValueError("ROI must be at least 16×16 pixels.")
    return x1,y1,x2,y2

def screen(raw, rois, sensitivity=55, include_image=True):
    start=time.perf_counter()
    image=decode_image(raw)
    h,w=image.shape[:2]
    if not isinstance(rois,list) or not 1<=len(rois)<=4:
        raise ValueError("Draw one to four inspection ROIs.")
    if not isinstance(sensitivity,(int,float)) or isinstance(sensitivity,bool) or not math.isfinite(sensitivity) or not 0<=sensitivity<=100:
        raise ValueError("Sensitivity must be between 0 and 100.")
    bounds=[roi_bounds(r,w,h) for r in rois]
    overlay=image.copy(); gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    candidates=[]; regions=[]
    cyan=(220,201,31); amber=(0,174,255); red=(50,70,230)
    for r,(x1,y1,x2,y2) in enumerate(bounds,1):
        g=gray[y1:y2,x1:x2]; rh,rw=g.shape; area=rh*rw
        mean=float(g.mean()); focus=float(cv2.Laplacian(g,cv2.CV_64F).var())
        dark=float(np.count_nonzero(g<18)/area); bright=float(np.count_nonzero(g>245)/area)
        quality=[]
        # These are deliberately conservative, heuristic image-quality gates, NOT railway standards.
        if focus<20: quality.append("low local edge sharpness")
        if dark>.65: quality.append("mostly underexposed")
        if bright>.65: quality.append("mostly saturated")
        if float(g.std())<5: quality.append("very low local contrast")
        cv2.rectangle(overlay,(x1,y1),(x2-1,y2-1),red if quality else cyan,2)
        cv2.putText(overlay,f"ROI {r} {'REVIEW QUALITY' if quality else ''}",(x1+4,max(17,y1+17)),cv2.FONT_HERSHEY_SIMPLEX,.48,red if quality else cyan,1,cv2.LINE_AA)
        blur=cv2.GaussianBlur(g,(3,3),0)
        median=float(np.median(blur)); low=max(10,int(median*.58)); high=max(low+10,min(255,int(median*1.35)))
        edge=cv2.Canny(blur,low,high)
        density=float(np.count_nonzero(edge)/area)
        minimum=max(12,int(max(rh,rw)*.10))
        lines=cv2.HoughLinesP(edge,1,np.pi/180,threshold=max(12,minimum//3),minLineLength=minimum,maxLineGap=5)
        line_count=0 if lines is None else len(lines)
        # Record structural edges as image evidence; Hough lines are not identified rails.
        if lines is not None and not quality:
            for (a,b,c,d) in lines[:,0,:][:50]:
                cv2.line(overlay,(int(a+x1),int(b+y1)),(int(c+x1),int(d+y1)),cyan,1,cv2.LINE_AA)
        selected=0
        if not quality:
            # Local dark structures in relatively uniform rail-head ROIs.
            k=max(7,min(23,(min(rh,rw)//8)|1))
            kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))
            bh=cv2.morphologyEx(g,cv2.MORPH_BLACKHAT,kernel)
            closed=cv2.morphologyEx(g,cv2.MORPH_CLOSE,kernel)
            cutoff=int(round(39-sensitivity*.25))
            _,mask=cv2.threshold(bh,cutoff,255,cv2.THRESH_BINARY)
            n,labels,stats,centroids=cv2.connectedComponentsWithStats(mask,8,cv2.CV_32S)
            marks=[]
            # Ignore isolated pixels, ROI-boundary artifacts and broad shadow regions.
            for j in range(1,n):
                a,b,bw,bhgt,pix=map(int,stats[j])
                if pix<10 or pix>area*.10 or min(a,b)<2 or a+bw>=rw-2 or b+bhgt>=rh-2:
                    continue
                ys,xs=np.where(labels[b:b+bhgt,a:a+bw]==j)
                if len(xs)<10: continue
                points=np.column_stack((xs.astype('float32')+a,ys.astype('float32')+b))
                (_, _),(d1,d2), angle=cv2.minAreaRect(points)
                length=max(d1,d2); width=max(1.,min(d1,d2))
                if length<max(9,min(rh,rw)*.08) or length/width<2.2 or width>max(12,k): continue
                local=float(np.mean(g[points[:,1].astype(int),points[:,0].astype(int)]))
                contrast=float(np.mean(closed[points[:,1].astype(int),points[:,0].astype(int)]))-local
                # Not confidence or probability, sorting only by measured contrast.
                marks.append((contrast,length,width,pix,a,b,bw,bhgt))
            marks.sort(reverse=True)
            for contrast,length,width,pix,a,b,bw,bhgt in marks[:20]:
                cid=f"R{r}-{selected+1}"
                x,y=x1+a,y1+b
                candidates.append({"id":cid,"roi":r,"type":"elongated dark-mark candidate","bbox_px":[x,y,bw,bhgt],
                                   "length_px":round(float(length),2),"width_px":round(float(width),2),
                                   "pixel_area":pix,"mean_local_contrast":round(contrast,2)})
                cv2.rectangle(overlay,(x,y),(x+bw,y+bhgt),amber,2)
                cv2.putText(overlay,cid,(x,max(14,y-4)),cv2.FONT_HERSHEY_SIMPLEX,.48,amber,1,cv2.LINE_AA)
                selected+=1
        regions.append({"roi":r,"bounds_px":[x1,y1,x2-x1,y2-y1],"mean_intensity":round(mean,2),
                        "focus_variance":round(focus,2),"underexposed_pct":round(dark*100,2),"saturated_pct":round(bright*100,2),
                        "edge_density_pct":round(density*100,2),"hough_segments":line_count,
                        "candidate_count":selected,"quality_flags":quality,
                        "screened":not bool(quality)})
    result={"engine":"OpenCV "+cv2.__version__,"algorithm_version":VERSION,"captured_at_utc":datetime.now(timezone.utc).isoformat(),
            "sha256":hashlib.sha256(raw).hexdigest(),"width_px":w,"height_px":h,"sensitivity":sensitivity,"rois":rois,
            "regions":regions,"candidates":candidates,
            "screening_status":"quality review required" if any(r["quality_flags"] for r in regions) else "candidate review required" if candidates else "no candidates from this method",
            "disclaimer":"Pixel-scale visual screening only. Not validated crack, rail gauge, wear or safety assessment. Zero candidates does not mean safe."}
    if include_image:
        result["annotated_jpeg"]="data:image/jpeg;base64,"+base64.b64encode(encode_image(overlay)).decode()
    result["processing_ms"]=round((time.perf_counter()-start)*1000,1)
    return result

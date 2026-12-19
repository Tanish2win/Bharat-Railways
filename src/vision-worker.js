/* Actual OpenCV.js/WASM image screening in a separate worker. No network upload. */
'use strict';
let cvModule;
const now=()=>performance.now(),round=(n,d=2)=>Number(n.toFixed(d));
async function boot(){
  try{
    importScripts('opencv.js');
    let cv=self.cv;
    if(cv && typeof cv.then==='function') await new Promise((resolve,reject)=>cv.then(m=>{cv=m;resolve()},reject));
    if(!cv?.Mat) throw Error('OpenCV runtime did not initialize.');
    cvModule=cv;
    self.postMessage({type:'ready',version:'4.10.0',runtime:'OpenCV.js/WASM'});
  }catch(e){self.postMessage({type:'boot-error',message:String(e?.message||e)});}
}
boot();
const range=(x,a,b)=>Math.max(a,Math.min(b,x));
function bounds(roi,w,h){
 if(!Array.isArray(roi)||roi.length!==4||roi.some(x=>!Number.isFinite(x)))throw Error('Invalid ROI.');
 const [x,y,a,b]=roi;if(x<0||y<0||a<=0||b<=0||x+a>1.00001||y+b>1.00001)throw Error('ROI outside frame.');
 const x1=Math.round(x*w),y1=Math.round(y*h),x2=Math.min(w,Math.round((x+a)*w)),y2=Math.min(h,Math.round((y+b)*h));
 if(x2-x1<16||y2-y1<16)throw Error('Each ROI must be at least 16 × 16 pixels.');
 return [x1,y1,x2-x1,y2-y1];
}
async function analyze(msg){
 const cv=cvModule, {width:w,height:h,rgba,rois,sensitivity}=msg;
 if(!cv)throw Error('OpenCV is not ready.');
 if(!Number.isInteger(w)||!Number.isInteger(h)||w<64||h<64||w*h>5e6||rgba.byteLength!==w*h*4)throw Error('Invalid frame dimensions.');
 if(!Array.isArray(rois)||rois.length<1||rois.length>4)throw Error('Draw one to four regions.');
 if(!Number.isFinite(sensitivity)||sensitivity<0||sensitivity>100)throw Error('Sensitivity must be 0–100.');
 const rects=rois.map(r=>bounds(r,w,h)),started=now(),stack=[];
 const own=x=>(stack.push(x),x);
 try{
  const img=own(new cv.Mat(h,w,cv.CV_8UC4));img.data.set(new Uint8Array(rgba));
  const gray=own(new cv.Mat()),overlay=own(img.clone());cv.cvtColor(img,gray,cv.COLOR_RGBA2GRAY);
  const candidates=[],regions=[],cyan=new cv.Scalar(27,208,225,255),amber=new cv.Scalar(255,180,39,255),red=new cv.Scalar(255,103,98,255);
  for(let r=0;r<rects.length;r++){
   const mark=stack.length,[x,y,rw,rh]=rects[r],n=rw*rh;
   try{
    const g=own(gray.roi(new cv.Rect(x,y,rw,rh))),v=own(g.clone()).data;
    let sum=0,sq=0,low=0,high=0;
    for(let i=0;i<n;i++){const a=v[i];sum+=a;sq+=a*a;if(a<18)low++;if(a>245)high++}
    const mean=sum/n,sd=Math.sqrt(Math.max(0,sq/n-mean*mean));
    const lap=own(new cv.Mat()),meanMat=own(new cv.Mat()),sdMat=own(new cv.Mat());
    cv.Laplacian(g,lap,cv.CV_64F);cv.meanStdDev(lap,meanMat,sdMat);
    const focus=sdMat.data64F[0]**2,quality=[];
    if(focus<20)quality.push('Low local edge sharpness');
    if(low/n>.65)quality.push('Mostly underexposed');
    if(high/n>.65)quality.push('Mostly saturated');
    if(sd<5)quality.push('Very low contrast');
    const blur=own(new cv.Mat()),edge=own(new cv.Mat()),lines=own(new cv.Mat());
    cv.GaussianBlur(g,blur,new cv.Size(3,3),0,0,cv.BORDER_DEFAULT);
    const t1=range(Math.round(mean*.58),10,245),t2=range(Math.round(mean*1.35),t1+10,255);
    cv.Canny(blur,edge,t1,t2);
    let minLen=Math.max(12,Math.round(Math.max(rw,rh)*.1));
    cv.HoughLinesP(edge,lines,1,Math.PI/180,Math.max(12,Math.round(minLen/3)),minLen,5);
    cv.rectangle(overlay,new cv.Point(x,y),new cv.Point(x+rw-1,y+rh-1),quality.length?red:cyan,2);
    cv.putText(overlay,'ROI '+(r+1)+(quality.length?' QUALITY REVIEW':''),new cv.Point(x+4,Math.max(16,y+17)),cv.FONT_HERSHEY_SIMPLEX,.48,quality.length?red:cyan,1,cv.LINE_AA);
    if(!quality.length){
     for(let i=0;i<Math.min(lines.rows,50);i++){
      const p=lines.data32S.subarray(i*4,i*4+4);
      cv.line(overlay,new cv.Point(p[0]+x,p[1]+y),new cv.Point(p[2]+x,p[3]+y),cyan,1,cv.LINE_AA);
     }
    }
    let count=0;
    if(!quality.length){
      const k=Math.max(7,Math.min(23,(Math.floor(Math.min(rw,rh)/8)|1)));
      const kernel=own(cv.getStructuringElement(cv.MORPH_ELLIPSE,new cv.Size(k,k))),bh=own(new cv.Mat()),mask=own(new cv.Mat()),con=own(new cv.MatVector()),hier=own(new cv.Mat());
      cv.morphologyEx(g,bh,cv.MORPH_BLACKHAT,kernel);
      cv.threshold(bh,mask,Math.round(39-sensitivity*.25),255,cv.THRESH_BINARY);
      cv.findContours(mask,con,hier,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE);
      const hits=[];
      for(let j=0;j<con.size();j++){
       const contour=con.get(j);
       try{
        const area=cv.contourArea(contour),b=cv.boundingRect(contour), {x:bx,y:by,width:bw,height:bhgt}=b;
        if(area<7||area>n*.10||Math.min(bx,by)<2||bx+bw>=rw-2||by+bhgt>=rh-2)continue;
        const rotated=cv.minAreaRect(contour),length=Math.max(rotated.size.width,rotated.size.height),width=Math.max(1,Math.min(rotated.size.width,rotated.size.height));
        if(length<Math.max(9,Math.min(rw,rh)*.08)||length/width<2.2||width>Math.max(12,k))continue;
        const response=bh.roi(b),mx=mask.roi(b);
        let contrast;try{contrast=cv.mean(response,mx)[0]}finally{response.delete();mx.delete()}
        hits.push({length,width,area,contrast,b});
       }finally{contour.delete()}
      }
      hits.sort((a,b)=>b.contrast-a.contrast);
      for(const hit of hits.slice(0,20)){
        const {b,length,width,area,contrast}=hit,id='R'+(r+1)+'-'+(++count);
        const bx=x+b.x,by=y+b.y;
        candidates.push({id,roi:r+1,type:'Elongated dark-mark candidate',bbox_px:[bx,by,b.width,b.height],length_px:round(length),width_px:round(width),contour_area_px2:round(area),mean_blackhat_response:round(contrast)});
        cv.rectangle(overlay,new cv.Point(bx,by),new cv.Point(bx+b.width,by+b.height),amber,2);
        cv.putText(overlay,id,new cv.Point(bx,Math.max(13,by-4)),cv.FONT_HERSHEY_SIMPLEX,.5,amber,1,cv.LINE_AA);
      }
    }
    regions.push({roi:r+1,bounds_px:[x,y,rw,rh],focus_variance:round(focus),mean_intensity:round(mean),contrast_sd:round(sd),underexposed_pct:round(low/n*100),saturated_pct:round(high/n*100),edge_density_pct:round(cv.countNonZero(edge)/n*100),hough_segments:lines.rows,candidate_count:count,quality_flags:quality,screened:quality.length===0});
   }finally{while(stack.length>mark)stack.pop().delete()}
  }
  const pixels=new Uint8ClampedArray(overlay.data);
  const processing_ms=round(now()-started,1);
  const sha=await crypto.subtle.digest('SHA-256',rgba);
  const hash=Array.from(new Uint8Array(sha)).map(a=>a.toString(16).padStart(2,'0')).join('');
  const result={engine:'OpenCV.js 4.10.0 / WASM',algorithm_version:'5.0.0',processed_at_utc:new Date().toISOString(),frame_sha256_rgba:hash,width_px:w,height_px:h,rois,sensitivity,regions,candidates,processing_ms,
    screening_status:regions.some(r=>r.quality_flags.length)?'QUALITY REVIEW REQUIRED':candidates.length?'CANDIDATE REVIEW REQUIRED':'NO CANDIDATES FROM THIS METHOD',
    disclaimer:'Visual screening only. Not a validated crack, wear, gauge or safety assessment; zero candidates does not establish safety.'};
  self.postMessage({type:'result',id:msg.id,result,pixels:pixels.buffer},[pixels.buffer]);
 }finally{while(stack.length)stack.pop().delete()}
}
self.onmessage=async e=>{if(e.data.type!=='analyze')return;try{await analyze(e.data)}catch(err){self.postMessage({type:'error',id:e.data.id,message:typeof err==='number'?'OpenCV rejected the frame or analysis settings.':String(err?.message||err)})}};

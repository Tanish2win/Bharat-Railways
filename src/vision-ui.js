'use strict';
const $=id=>document.getElementById(id),display=$('display'),capture=$('capture'),video=$('video'),ctx=display.getContext('2d'),capCtx=capture.getContext('2d',{willReadFrequently:true});
const defaults=[[.22,.10,.15,.8],[.63,.10,.15,.8]],clone=x=>JSON.parse(JSON.stringify(x)),esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let worker,ready=false,busy=false,activeId=0,sourceType='image',sourceName='',sourceDetail='',synthetic=true,sourceToken=0,sourceURL=null,stream=null,hasFrame=false,rois=clone(defaults),view='input',drag=null,frameW=0,frameH=0,scan=false,scanTimer=null,latest=null,output=null,review={},log=[],sampleNumber=0,sourceTime=null;
const setFeedback=(m,err=false)=>{$('feedback').textContent=m;$('feedback').classList.toggle('error',err)};
const timeLabel=n=>Number.isFinite(n)?n.toFixed(2)+' s':'—';
function clock(){$('clock').textContent=new Date().toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false})+' IST'}clock();setInterval(clock,1000);
function controls(){
 $('analyze').disabled=!ready||busy||!hasFrame||rois.length===0;
 $('scan').disabled=!ready||(!scan&&busy)||sourceType==='image'||!hasFrame||rois.length===0;
 $('scan').textContent=scan?'Stop scan':'Start scan';
 $('exportJson').disabled=!latest;$('saveFrame').disabled=!latest;
 $('annotatedTab').disabled=!output;$('historyCsv').disabled=!log.length;
 $('undoROI').disabled=!rois.length;$('clearRois').disabled=!rois.length;
}
function sourceInfo(){$('sourceLabel').textContent=sourceName;$('sourceMeta').textContent=sourceDetail;$('resolution').textContent=hasFrame?frameW+' × '+frameH+' analysis pixels · '+(synthetic?'synthetic test data':'user-supplied input'):'Waiting for frame';$('emptyState').hidden=hasFrame}
function draw(){
 if(!hasFrame)return;
 display.width=frameW;display.height=frameH;
 if(view==='output'&&output){ctx.putImageData(output,0,0)}
 else{
  ctx.drawImage(capture,0,0);ctx.font=Math.max(12,frameW/75)+'px monospace';ctx.lineWidth=Math.max(2,frameW/550);
  const visible=rois.concat(drag?[drag.box]:[]);
  visible.forEach((r,i)=>{const [x,y,w,h]=r;ctx.strokeStyle='#21d7df';ctx.fillStyle='#10aab01b';ctx.fillRect(x*frameW,y*frameH,w*frameW,h*frameH);ctx.strokeRect(x*frameW,y*frameH,w*frameW,h*frameH);ctx.fillStyle='#132b34';ctx.fillRect(x*frameW,y*frameH,Math.max(55,frameW*.07),Math.max(22,frameW*.026));ctx.fillStyle='#bcfcff';ctx.fillText('ROI '+(i+1),x*frameW+4,y*frameH+Math.max(15,frameW*.019))});
 }
 $('canvasBadge').textContent=view==='output'?'OPENCV OUTPUT':'INPUT FRAME · DRAW ROI';$('originalTab').classList.toggle('selected',view==='input');$('annotatedTab').classList.toggle('selected',view==='output');display.style.cursor=view==='output'?'default':'crosshair';
}
function syncRois(){
 $('roiCount').textContent=rois.length+' ROI'+(rois.length===1?'':'s');$('roiList').innerHTML=rois.length?rois.map((r,i)=>'<div class="roi-row"><b>ROI '+(i+1)+'</b><span>'+Math.round(r[2]*frameW)+' × '+Math.round(r[3]*frameH)+' px</span></div>').join(''):'<div class="roi-row">Draw a rectangle on the input frame.</div>';controls();
}
function invalidate(){
 latest=null;output=null;review={};view='input';$('candidateCount').textContent=$('qualityCount').textContent=$('lineCount').textContent=$('processMs').textContent='—';
 $('resultStatus').textContent='AWAITING ANALYSIS';$('resultStatus').classList.remove('warn');$('candidates').innerHTML='<tr><td colspan="5" class="empty">Run analysis to populate the register.</td></tr>';$('regions').innerHTML='<tr><td colspan="4" class="empty">No measurement yet.</td></tr>';draw();controls();
}
function stopScan(){scan=false;clearTimeout(scanTimer);scanTimer=null;controls()}
function stopMedia(){stopScan();video.pause();video.srcObject=null;if(stream){stream.getTracks().forEach(t=>t.stop());stream=null}video.removeAttribute('src');video.load();if(sourceURL){URL.revokeObjectURL(sourceURL);sourceURL=null}$('stopCamera').hidden=true;$('videoControls').hidden=true}
function resetSource(kind,name,detail,test){sourceToken++;stopMedia();sourceType=kind;sourceName=name;sourceDetail=detail;synthetic=test;hasFrame=false;sourceTime=null;rois=test?clone(defaults):[];invalidate();syncRois();sourceInfo();return sourceToken}
function setFrame(el,w,h){
 if(w<64||h<64)throw Error('Frame must be at least 64 × 64 pixels.');
 // Limit device memory; report exact dimensions used by OpenCV.
 const scale=Math.min(1,Math.sqrt(5e6/(w*h)),2400/Math.max(w,h));
 frameW=Math.max(64,Math.round(w*scale));frameH=Math.max(64,Math.round(h*scale));
 capture.width=frameW;capture.height=frameH;capCtx.drawImage(el,0,0,frameW,frameH);
 hasFrame=true;sourceInfo();syncRois();draw();
}
async function loadImage(src,name,detail,test,urlObject=false){
 const token=resetSource('image',name,detail,test);
 if(urlObject)sourceURL=src;
 const image=new Image();
 try{image.src=src;await image.decode();if(token!==sourceToken)return;setFrame(image,image.naturalWidth,image.naturalHeight);setFeedback(test?'Bench frame loaded. Run OpenCV analysis or change the inspection regions.':'Image decoded. Draw one to four rail-head regions before analysis.');if(test&&ready)runAnalysis()}
 catch(e){if(token===sourceToken)setFeedback('Image could not be decoded: '+e.message,true)}
}
function captureVideo(){if(video.readyState<2||!video.videoWidth)throw Error('Wait for a decoded video frame.');sourceTime=sourceType==='camera'?null:video.currentTime;setFrame(video,video.videoWidth,video.videoHeight)}
async function loadVideo(src,name,detail,test,urlObject=false){
 const token=resetSource('video',name,detail,test);if(urlObject)sourceURL=src;
 try{video.preload='auto';video.src=src;
  await new Promise((resolve,reject)=>{video.onloadeddata=()=>resolve();video.onerror=()=>reject(Error('Unsupported video codec or invalid file'));if(video.readyState>=2)resolve()});
  if(token!==sourceToken)return;video.pause();captureVideo();$('videoControls').hidden=false;$('seek').max=Number.isFinite(video.duration)?video.duration:1;$('seek').value=0;$('videoTime').textContent=timeLabel(video.currentTime);setFeedback(test?'Synthetic video loaded. Start scan or seek to a frame.':'Video decoded. Draw regions on a frame, then analyze or start scan.');if(test&&ready)runAnalysis();
 }catch(e){if(token===sourceToken)setFeedback(e.message,true)}
}
async function openCamera(){
 const token=resetSource('camera','Authorized camera','Live browser media · no GPS or calibrated scale',false);
 if(!navigator.mediaDevices?.getUserMedia){setFeedback('Camera requires a secure HTTPS page or localhost and browser permission.',true);return}
 try{let media=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1280},height:{ideal:720}},audio:false});
 if(token!==sourceToken){media.getTracks().forEach(t=>t.stop());return}stream=media;video.srcObject=media;await video.play();if(token!==sourceToken)return;captureVideo();$('stopCamera').hidden=false;setFeedback('Camera connected. Draw inspection regions on the captured frame; run analysis or scan.')}
 catch(e){if(token===sourceToken){stopMedia();setFeedback('Camera unavailable: '+e.message,true)}}
}
function runAnalysis(){
 if(!ready||busy||!hasFrame||!rois.length)return;
 if(sourceType!=='image'){try{captureVideo()}catch(e){setFeedback(e.message,true);stopScan();return}}
 const img=capCtx.getImageData(0,0,frameW,frameH),id=++activeId;
 const meta={token:sourceToken,source:sourceName,source_type:sourceType,synthetic,video_time_s:sourceTime,frame_sequence:++sampleNumber,operator_context:{asset_ref:$('assetRef').value.trim(),location_ref:$('locationRef').value.trim(),location_source:'manual/unverified'}};
 pending={id,meta};busy=true;controls();setFeedback('Computing OpenCV features on this device…');worker.postMessage({type:'analyze',id,width:frameW,height:frameH,rgba:img.data.buffer,rois:clone(rois),sensitivity:+$('sensitivity').value},[img.data.buffer]);
}
let pending=null;
function renderLog(){
 $('history').innerHTML=log.length?log.slice().reverse().map(x=>'<tr><td class="mono">'+x.frame_sequence+'</td><td>'+esc(x.source)+(x.synthetic?' · synthetic':'')+'</td><td>'+esc(x.video_time_s===null?new Date(x.processed_at_utc).toLocaleTimeString('en-IN'):timeLabel(x.video_time_s))+'</td><td>'+x.candidate_count+'</td><td>'+x.quality_warnings+'</td><td>'+x.processing_ms+' ms</td></tr>').join(''):'<tr><td colspan="6" class="empty">No processed frames.</td></tr>';controls();
}
function renderResult(r){
 $('candidateCount').textContent=r.candidates.length;$('qualityCount').textContent=r.regions.filter(x=>x.screened).length+'/'+r.regions.length;$('lineCount').textContent=r.regions.reduce((a,x)=>a+x.hough_segments,0);$('processMs').textContent=r.processing_ms+' ms';
 $('resultStatus').textContent=r.screening_status;$('resultStatus').classList.toggle('warn',r.screening_status!=='NO CANDIDATES FROM THIS METHOD');
 $('candidates').innerHTML=r.candidates.length?r.candidates.map(c=>'<tr><td><strong>'+esc(c.id)+'</strong><br><small>ROI '+c.roi+'</small></td><td>'+c.length_px+' px</td><td>'+c.width_px+' px</td><td>'+c.mean_blackhat_response+'</td><td><select data-review="'+esc(c.id)+'" aria-label="Review '+esc(c.id)+'"><option>Unreviewed</option><option>Inspect manually</option><option>Likely artifact</option></select></td></tr>').join(''):'<tr><td colspan="5" class="empty">No marks returned. This does not establish track fitness.</td></tr>';
 document.querySelectorAll('[data-review]').forEach(s=>s.onchange=()=>{review[s.dataset.review]=s.value});
 $('regions').innerHTML=r.regions.map(x=>'<tr><td>ROI '+x.roi+'</td><td>'+x.focus_variance+'</td><td>'+x.edge_density_pct+'%</td><td title="'+esc(x.quality_flags.join('; '))+'">'+(x.quality_flags.length?esc(x.quality_flags.join('; ')):'Dark '+x.underexposed_pct+'% / sat '+x.saturated_pct+'%')+'</td></tr>').join('');
 $('frameLabel').textContent='Sample '+r.frame_sequence+' · '+(r.video_time_s===null?'image/camera':timeLabel(r.video_time_s));view='output';draw();controls();
}
function schedule(){if(!scan)return;if(sourceType==='video'&&video.ended){stopScan();setFeedback('Reached end of video. Session log available.');return}scanTimer=setTimeout(runAnalysis,+$('cadence').value)}
try{
 worker=new Worker('./assets/vision-worker.js');
 worker.onmessage=e=>{
  const m=e.data;
  if(m.type==='ready'){ready=true;$('engineStatus').className='engine ready';$('engineStatus').innerHTML='<i></i> OpenCV '+esc(m.version)+' READY';setFeedback('OpenCV loaded locally.');controls();if(hasFrame&&synthetic)runAnalysis();return}
  if(m.type==='boot-error'){setFeedback('OpenCV initialization failed: '+m.message,true);$('engineStatus').className='engine error';$('engineStatus').textContent='OpenCV unavailable';return}
  if(m.id!==pending?.id)return;
  const meta=pending.meta;busy=false;pending=null;
  if(meta.token!==sourceToken){controls();return}
  if(m.type==='error'){setFeedback(m.message,true);stopScan();controls();return}
  if(m.type==='result'){
   latest={...m.result,...meta};delete latest.token;output=new ImageData(new Uint8ClampedArray(m.pixels),latest.width_px,latest.height_px);review={};
   log.push({frame_sequence:latest.frame_sequence,source:latest.source,asset_ref:latest.operator_context.asset_ref,location_ref:latest.operator_context.location_ref,synthetic:latest.synthetic,video_time_s:latest.video_time_s,processed_at_utc:latest.processed_at_utc,candidate_count:latest.candidates.length,quality_warnings:latest.regions.filter(r=>!r.screened).length,processing_ms:latest.processing_ms,frame_sha256_rgba:latest.frame_sha256_rgba});if(log.length>150)log.shift();
   renderResult(latest);renderLog();setFeedback('Frame processed. '+latest.candidates.length+' mark candidate(s); review image quality and evidence.');schedule();
  }
 };worker.onerror=e=>{ready=false;busy=false;stopScan();$('engineStatus').className='engine error';$('engineStatus').textContent='OpenCV worker error';setFeedback('OpenCV worker error: '+e.message,true);controls()};
}catch(e){setFeedback('Web Worker unavailable. '+e.message,true)}
function normalized(e){const b=display.getBoundingClientRect();return [Math.max(0,Math.min(1,(e.clientX-b.left)/b.width)),Math.max(0,Math.min(1,(e.clientY-b.top)/b.height))]}
display.onpointerdown=e=>{if(!hasFrame||busy||scan||view!=='input'||rois.length>=4){if(rois.length>=4)setFeedback('Maximum four regions. Clear or undo a region first.');return}const p=normalized(e);drag={start:p,box:[...p,0,0]};display.setPointerCapture(e.pointerId)};
display.onpointermove=e=>{if(!drag)return;const [x,y]=normalized(e),[sx,sy]=drag.start;drag.box=[Math.min(x,sx),Math.min(y,sy),Math.abs(x-sx),Math.abs(y-sy)];draw()};
display.onpointerup=e=>{if(!drag)return;const r=drag.box;drag=null;if(r[2]*frameW>=16&&r[3]*frameH>=16){rois.push(r);invalidate();syncRois();setFeedback('ROI added. Run analysis.')}else draw()};display.onpointercancel=()=>{drag=null;draw()};
const changeRois=fn=>{if(busy||scan){setFeedback('Stop scan and wait for current frame before editing regions.');return}fn();invalidate();syncRois()};
$('clearRois').onclick=()=>changeRois(()=>rois=[]);$('undoROI').onclick=()=>changeRois(()=>rois.pop());$('defaultRois').onclick=()=>changeRois(()=>rois=clone(defaults));
$('sensitivity').oninput=e=>{$('sensValue').textContent=e.target.value;if(!scan&&!busy){invalidate();setFeedback('Sensitivity changed. Run analysis again.')}};
$('originalTab').onclick=()=>{view='input';draw()};$('annotatedTab').onclick=()=>{if(output){view='output';draw()}};
$('analyze').onclick=()=>{stopScan();runAnalysis()};
$('scan').onclick=async()=>{if(scan){stopScan();video.pause();setFeedback('Scan stopped. Last processed frame remains available.');return}if(!hasFrame||!rois.length||sourceType==='image')return;try{if(sourceType==='video'&&video.ended)video.currentTime=0;await video.play();scan=true;controls();runAnalysis()}catch(e){setFeedback(e.message,true)}};
$('sampleImage').onclick=()=>loadImage('./assets/synthetic-bench.jpg','Synthetic bench target','Controlled painted marks · not field data',true);
$('sampleVideo').onclick=()=>loadVideo('./assets/synthetic-bench.webm','Synthetic bench video','Controlled moving target · not field data',true);
$('mediaFile').onchange=e=>{const file=e.target.files[0];if(!file)return;if(file.size>200*1024*1024){setFeedback('File exceeds 200 MB browser prototype limit.',true);return}const u=URL.createObjectURL(file);if(file.type.startsWith('video/')||/\.(mp4|webm|mov)$/i.test(file.name))loadVideo(u,file.name,'Uploaded video · measurements in pixels',false,true);else loadImage(u,file.name,'Uploaded image · measurements in pixels',false,true);e.target.value=''};
$('camera').onclick=openCamera;$('stopCamera').onclick=()=>{stopMedia();sourceType='image';sourceDetail='Camera disconnected · retained last sampled frame';sourceInfo();controls();setFeedback('Camera stopped. Last source frame retained.')};
$('playVideo').onclick=async()=>{if(video.paused){try{await video.play()}catch(e){setFeedback(e.message,true)}}else{video.pause();stopScan();if(!busy){captureVideo();invalidate()}}$('playVideo').textContent=video.paused?'▶ Play video':'Ⅱ Pause video'};
video.ontimeupdate=()=>{if(sourceType==='video'){$('seek').value=video.currentTime;$('videoTime').textContent=timeLabel(video.currentTime)}};
video.onseeked=()=>{if(sourceType==='video'&&!busy&&!scan){captureVideo();invalidate();setFeedback('Seeked to new frame. Run analysis.')}};
video.onended=()=>{if(sourceType==='video'){$('playVideo').textContent='▶ Play video';stopScan()}};
$('seek').oninput=e=>{stopScan();video.pause();video.currentTime=+e.target.value};
function download(name,blob){const a=document.createElement('a'),u=URL.createObjectURL(blob);a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),2000)}
$('exportJson').onclick=()=>{if(latest)download('bharat-vision-evidence-'+latest.frame_sequence+'.json',new Blob([JSON.stringify({...latest,review_decisions:review},null,2)],{type:'application/json'}))};
$('saveFrame').onclick=()=>{if(!output)return;const c=document.createElement('canvas');c.width=output.width;c.height=output.height;c.getContext('2d').putImageData(output,0,0);c.toBlob(b=>{if(b)download('bharat-annotated-'+latest.frame_sequence+'.png',b)},'image/png')};
$('historyCsv').onclick=()=>{const keys=['frame_sequence','source','asset_ref','location_ref','synthetic','video_time_s','processed_at_utc','candidate_count','quality_warnings','processing_ms','frame_sha256_rgba'];const safe=x=>{let s=String(x??'');if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};download('bharat-vision-log.csv',new Blob([keys.join(',')+'\n'+log.map(r=>keys.map(k=>safe(r[k])).join(',')).join('\n')],{type:'text/csv'}))};
$('clearHistory').onclick=()=>{log=[];renderLog()};$('menu').onclick=()=>$('sidebar').classList.toggle('open');
window.addEventListener('pagehide',()=>{stopMedia();worker?.terminate()});
$('sampleImage').click();

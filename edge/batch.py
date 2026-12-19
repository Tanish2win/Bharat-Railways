"""Process an image or sampled video file locally, writing evidence and CSV."""
import argparse,base64,csv,json
from pathlib import Path
from .vision import cv2,screen,encode_image,DEFAULT_ROIS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--out",type=Path,default=Path("inspection-results"))
    p.add_argument("--rois",type=json.loads,required=True,help='JSON normalized rectangles e.g. [[0.2,0.1,0.15,0.8]]')
    p.add_argument("--sensitivity",type=int,default=55)
    p.add_argument("--every",type=int,default=15,help="Analyze every Nth decoded video frame")
    p.add_argument("--max-frames",type=int,default=300,help="Maximum processed video frames")
    args=p.parse_args()
    if args.every<1 or args.max_frames<1:p.error("Positive frame interval and limit required.")
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    def process(raw,index,seconds):
        result=screen(raw,args.rois,args.sensitivity)
        annotated=result.pop("annotated_jpeg")
        stem=f"frame_{index:06d}"
        (args.out/(stem+".jpg")).write_bytes(base64.b64decode(annotated.split(",")[1]))
        (args.out/(stem+".json")).write_text(json.dumps({"source":str(args.input),"frame_index":index,"video_time_s":seconds,**result},indent=2))
        rows.append([index,seconds,result["screening_status"],len(result["candidates"]),result["processing_ms"],result["sha256"]])
        print(stem,result["screening_status"],len(result["candidates"]),flush=True)
    if args.input.suffix.lower() in (".jpg",".jpeg",".png"):
        process(args.input.read_bytes(),0,0)
    else:
        cap=cv2.VideoCapture(str(args.input))
        if not cap.isOpened():raise SystemExit("Cannot open video.")
        fps=cap.get(cv2.CAP_PROP_FPS); idx=0
        try:
            while len(rows)<args.max_frames:
                ok,frame=cap.read()
                if not ok:break
                if idx%args.every==0:process(encode_image(frame),idx,round(idx/fps,3) if fps>0 else None)
                idx+=1
        finally:cap.release()
    if not rows:raise SystemExit("No frames decoded.")
    with (args.out/"summary.csv").open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["frame_index","video_time_s_approx","screening_status","candidate_count","processing_ms","sha256"]);writer.writerows(rows)
if __name__=="__main__":main()

"""Local-only edge gateway and frontend server. No acquired images are retained."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from pathlib import Path
from functools import partial
import argparse, json, base64, binascii, threading
from .vision import screen, cv2, VERSION, MAX_IMAGE_BYTES
MAX_REQUEST = 10_000_000

class Handler(SimpleHTTPRequestHandler):
    allowed_origins=set()
    slots=threading.BoundedSemaphore(2)
    def origin_allowed(self):
        origin=self.headers.get("Origin")
        # No Origin is accepted for CLI; browser origins must match own scheme/host or explicit whitelist.
        return not origin or origin=="http://"+self.headers.get("Host","") or origin in self.allowed_origins
    def end_headers(self):
        self.send_header("X-Content-Type-Options","nosniff")
        if self.path.startswith("/api/"):
            self.send_header("Cache-Control","no-store")
            origin=self.headers.get("Origin")
            if origin and self.origin_allowed():
                self.send_header("Access-Control-Allow-Origin",origin)
                self.send_header("Vary","Origin")
        super().end_headers()
    def json_reply(self,status,payload):
        data=json.dumps(payload,allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def do_OPTIONS(self):
        if not self.origin_allowed():
            return self.json_reply(403,{"error":"Origin not allowed"})
        self.send_response(204); self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
        # Explicit origin only; permits compatible browser private-network preflight.
        self.send_header("Access-Control-Allow-Private-Network","true")
        self.end_headers()
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/api/health":
            if not self.origin_allowed():return self.json_reply(403,{"error":"Origin not allowed"})
            return self.json_reply(200,{"status":"available","opencv":cv2.__version__,"algorithm_version":VERSION,"mode":"visual screening"})
        if path.startswith("/api/"):return self.json_reply(404,{"error":"Unknown endpoint"})
        return super().do_GET()
    def do_POST(self):
        if urlparse(self.path).path!="/api/analyze":
            return self.json_reply(404,{"error":"Unknown endpoint"})
        if not self.origin_allowed():return self.json_reply(403,{"error":"Origin not allowed"})
        try:
            length=int(self.headers.get("Content-Length","0"))
        except ValueError:return self.json_reply(400,{"error":"Invalid request length"})
        if not 0<length<=MAX_REQUEST:return self.json_reply(413,{"error":"Request too large or empty"})
        if self.headers.get_content_type()!="application/json":return self.json_reply(415,{"error":"JSON required"})
        if not self.slots.acquire(blocking=False):return self.json_reply(429,{"error":"Engine busy; retry after current frame finishes"})
        try:
            obj=json.loads(self.rfile.read(length))
            if not isinstance(obj,dict) or not isinstance(obj.get("image_b64"),str):
                raise ValueError("image_b64 and ROI array are required.")
            raw=base64.b64decode(obj["image_b64"],validate=True)
            if len(raw)>MAX_IMAGE_BYTES:raise ValueError("Image exceeds 7 MB.")
            result=screen(raw,obj.get("rois"),obj.get("sensitivity",55))
            self.json_reply(200,result)
        except (ValueError,TypeError,binascii.Error,cv2.error) as exc:
            self.json_reply(400,{"error":str(exc)[:250]})
        except Exception:
            self.json_reply(500,{"error":"Processing failure. Inspect gateway log."})
        finally:self.slots.release()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--origin",action="append",default=[],help="Explicit browser Origin, e.g. https://your-site.vercel.app")
    p.add_argument("--static",default=str(Path(__file__).resolve().parents[1]/"dist"))
    args=p.parse_args()
    directory=Path(args.static)
    if not directory.is_dir():p.error("Build the website first: npm run build")
    Handler.allowed_origins=set(args.origin)
    cv2.setNumThreads(2)
    httpd=ThreadingHTTPServer(("127.0.0.1",args.port),partial(Handler,directory=str(directory)))
    print(f"Bharat Railways OpenCV {cv2.__version__} • http://127.0.0.1:{args.port}",flush=True)
    print("Local experimental screening only. Ctrl+C to stop.",flush=True)
    try:httpd.serve_forever()
    except KeyboardInterrupt:pass
    finally:httpd.server_close()
if __name__=="__main__":main()

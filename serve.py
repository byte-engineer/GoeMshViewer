"""Local viewer for GeoMsh. Start it with:  uv run serve.py [--port 8123] [--exe path/to/geomsh.exe] [--no-open]"""
import argparse, json, re, shutil, struct, subprocess, tempfile, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEOMSH = HERE.parent / "GeoMsh"
FOLDERS = [HERE / "examples", GEOMSH / "examples", GEOMSH / "tests" / "parts"]

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8123)
ap.add_argument("--exe", type=Path, default=GEOMSH / "target" / "release" / "geomsh.exe")
ap.add_argument("--no-open", action="store_true")
args = ap.parse_args()

tmp = tempfile.TemporaryDirectory(prefix="geomsh-viewer-", ignore_cleanup_errors=True)
TMP = Path(tmp.name)
lock = threading.Lock()  # one mesh at a time
copied = None


def exe():
    """A copy of the newest geomsh.exe, so that cargo can always replace the original."""
    global copied
    if not args.exe.exists():
        raise RuntimeError(f"{args.exe} is missing. Run `cargo build --release` in GeoMsh first.")
    stamp = args.exe.stat().st_mtime_ns
    if copied != stamp:
        shutil.copyfile(args.exe, TMP / "geomsh.exe")
        copied = stamp
    return str(TMP / "geomsh.exe")


def models():
    return {f.name: f for d in FOLDERS if d.exists() for f in sorted(d.iterdir()) if f.suffix in (".json", ".step") or f.suffix == ".msh" and d == FOLDERS[0]}


def group(path):
    if path.suffix == ".step":
        return "STEP parts"
    if path.suffix == ".msh":
        return "2D" if path.stem.endswith("2d") else "3D, other elements"
    return "2D" if re.search(r'"Dimension"\s*:\s*2\b', path.read_text(encoding="utf-8")) else "3D, tetrahedra"


def step_model(path):
    """A model for a STEP file, with a size that suits its extent."""
    r = subprocess.run([exe(), "--list", str(path)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    lo, hi = [1e300] * 3, [-1e300] * 3
    for a, b in re.findall(r"^Solid .* from \((.*?)\) to \((.*?)\)", r.stdout, re.M):
        lo = [min(x, float(y)) for x, y in zip(lo, a.split(","))]
        hi = [max(x, float(y)) for x, y in zip(hi, b.split(","))]
    size = float(f"{max(h - l for l, h in zip(lo, hi)) / 12:.2g}") if hi[0] > lo[0] else 1
    return (
        "{\n"
        f'  "Size": {{"Max": {size}, "Growth": 0.3, "Curvature": 16}},\n'
        '  "Order": 1,\n'
        '  "Solids": [\n'
        f'    {{"Name": "part", "Attribute": 1, "Step": {{"File": {json.dumps(Path(path).as_posix())}}}}}\n'
        "  ]\n}\n"
    )


def mesh(text, name):
    """Run GeoMsh. Returns its messages and the mesh."""
    base = models().get(name)

    def absolute(m):  # files next to the original model
        f = base.parent / json.loads(m[2])
        return m[1] + json.dumps(f.as_posix()) if f.exists() else m[0]

    if base:
        text = re.sub(r'("File"\s*:\s*)("(?:[^"\\]|\\.)*")', absolute, text)
    with lock:
        model, out = TMP / "model.json", TMP / "model.msh"
        out.unlink(missing_ok=True)
        model.write_text(text, encoding="utf-8")
        try:
            r = subprocess.run([exe(), "-o", str(out), str(model)], capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            raise RuntimeError("GeoMsh took more than 5 minutes and was stopped")
        log = (r.stderr + r.stdout).replace(f"{model}: ", "").replace(f"Written to {out}", "").strip()
        if r.returncode or not out.exists():
            raise RuntimeError(log or f"GeoMsh ended with code {r.returncode}")
        return log, out.read_bytes()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def handle_request(self, route, data):
        # Other web pages must not be able to use this server
        if self.headers.get("Host") not in (f"localhost:{args.port}", f"127.0.0.1:{args.port}"):
            return self.reply(403, {"error": "wrong host"})
        try:
            if route == "/":
                self.reply(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif route == "/api/models":
                self.reply(200, [[name, group(f)] for name, f in models().items()])
            elif route == "/api/model" and data:
                f = models()[data["name"]]
                if f.suffix == ".msh":
                    return self.reply(200, f.read_bytes(), "application/octet-stream")
                self.reply(200, {"text": step_model(f) if f.suffix == ".step" else f.read_text(encoding="utf-8")})
            elif route == "/api/step" and data:  # a dropped STEP file
                f = TMP / (re.sub(r"[^\w-]", "_", Path(data["name"]).stem) + ".step")
                f.write_text(data["text"], encoding="utf-8")
                self.reply(200, {"text": step_model(f)})
            elif route == "/api/mesh" and data:
                log, msh = mesh(data["text"], data.get("name"))
                log = log.encode()
                self.reply(200, struct.pack("<I", len(log)) + log + msh, "application/octet-stream")
            else:
                self.reply(404, {"error": "not found"})
        except ConnectionError:
            pass
        except Exception as e:
            self.reply(400, {"error": str(e) or repr(e)})

    def do_GET(self):
        self.handle_request(self.path, None)

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":  # browsers do not send this across sites
            return self.reply(415, {"error": "JSON expected"})
        self.handle_request(self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

    def log_message(self, *_):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, two servers could share the port otherwise


server = Server(("127.0.0.1", args.port), Handler)
url = f"http://localhost:{args.port}/"
print(f"GeoMsh viewer: {url}   (Ctrl+C to stop)", flush=True)
if not args.no_open:
    webbrowser.open(url)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass

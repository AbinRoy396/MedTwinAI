"""Foreground synthetic-only loopback demo. Never attach to existing listeners."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.request import build_opener, ProxyHandler

ROOT=Path(__file__).resolve().parents[1]
FRONT=ROOT/"frontend"


def stop(child):
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=8)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def ensure_loopback_ports(ports=(3000,8000)):
    for port in ports:
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1",port))
            except OSError as exc:
                raise RuntimeError(f"Loopback port {port} unavailable. Stop the existing service or use Check mode.") from exc


def run(smoke):
    node=shutil.which("node")
    next_js=FRONT/"node_modules/next/dist/bin/next"
    if not node or not next_js.is_file():
        raise RuntimeError("Requires Node.js and npm ci in frontend")
    ensure_loopback_ports()
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    subprocess.run([sys.executable, "-c",
                    "import fastapi, uvicorn, sqlalchemy, sklearn, pandas, joblib, numpy, PIL"],
                   check=True)
    env={k:v for k,v in os.environ.items() if k.upper() in {
        "SYSTEMROOT","SYSTEMDRIVE","WINDIR","PATH","PATHEXT","TEMP","TMP","USERPROFILE",
        "LOCALAPPDATA","APPDATA","COMSPEC","HOME","LANG"}}
    env.update(NEXT_PUBLIC_API_URL="http://127.0.0.1:8000",NEXT_TELEMETRY_DISABLED="1")
    # Override frontend/.env.local for this build only.
    subprocess.run([node,str(next_js),"build"],cwd=FRONT,env=env,check=True)
    with TemporaryDirectory(prefix="medtwin-synthetic-") as temp, ExitStack() as stack:
        api=dict(env,MEDTWIN_AUTH="0",MEDTWIN_STORAGE="json",MEDTWIN_LOCAL_DEVELOPMENT="1",
                 MEDTWIN_STATE_FILE=str(Path(temp)/"fixture.json"),PYTHONPATH=str(ROOT/"backend"),
                 BACKEND_CORS_ORIGINS="http://127.0.0.1:3000",MEDTWIN_CONTAINER_BIND="0")
        processes=[]
        for command,folder,settings in [
            ([sys.executable,"-B","-m","app.serve"],ROOT,api),
            ([node,str(next_js),"start","-H","127.0.0.1","-p","3000"],FRONT,env)]:
            child=subprocess.Popen(command,cwd=folder,env=settings)
            processes.append(child)
            stack.callback(stop,child)
        opener=build_opener(ProxyHandler({}))
        for endpoint in ("8000/health","3000/"):
            for _ in range(90):
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("Demo service exited during startup")
                try:
                    with opener.open("http://127.0.0.1:"+endpoint,timeout=2) as r:
                        if r.status==200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Demo service failed health check")
        print("Synthetic only. No authentication. http://127.0.0.1:3000  Ctrl+C stops both services.",flush=True)
        while not smoke:
            if any(p.poll() is not None for p in processes):
                raise RuntimeError("Demo service exited")
            time.sleep(1)


if __name__=="__main__":
    try:
        run(sys.argv[1]=="smoke")
    except KeyboardInterrupt:
        pass

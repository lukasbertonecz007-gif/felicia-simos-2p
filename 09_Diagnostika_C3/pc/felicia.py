"""Felicia Log C3. Local UI, CLI, or file replay. No diagnostic writes."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

import capture
from capture import HERE,PROFILES,VERSIONS,Session,log_root

class Controller:
    def __init__(self,root,preview=False):
        self.root=Path(root)
        self.preview=preview
        self.lock=threading.Lock()
        self.session=None
        self.last=time.monotonic()
        self.closed=False

    def execute(self,action,options):
        with self.lock:
            self.last=time.monotonic()
            s=self.session
            running=s and not s.done.is_set()
            if action=='info':
                return dict(profiles=PROFILES,versions=VERSIONS,root=str(self.root),preview=self.preview,
                            axes=capture.CAL['11EAC']['axes'],changes=[i for i,(a,b) in enumerate(
                            zip(capture.CAL['11EAC']['serie'],capture.CAL['11EAC']['V3'])) if a!=b])
            if action=='state':return s.snapshot() if s else {}
            if action=='ports':return [] if self.preview else capture.ports()
            if action=='folder':
                if not self.preview and s and s.folder.is_dir():os.startfile(str(s.folder))
                return {}
            if action in ('stop','close'):
                if running:s.stop.set()
                if action=='close':self.closed=True
                return {}
            if action not in ('demo','start') or self.closed:raise ValueError('Neplatný požadavek.')
            if running:raise ValueError('Záznam už probíhá.')
            profile=options.get('profile')
            seconds=options.get('seconds')
            version=options.get('version')
            port=options.get('port')
            if type(profile)!=int or profile not in PROFILES:raise ValueError('Neplatný profil.')
            if type(seconds)!=int or seconds not in (5,15,30,60,120,300,600):raise ValueError('Neplatný čas.')
            if version not in VERSIONS:raise ValueError('Neplatná verze.')
            if action=='start':
                if self.preview:raise ValueError('Náhled nemá přístup k portům.')
                if port not in {p['port'] for p in capture.ports()}:raise ValueError('Zvol připojený port.')
            s=Session(self.root,'AUTO' if action=='start' else 'DEMO',profile,version,
                      port if action=='start' else '',seconds)
            self.session=s
            threading.Thread(target=s.run,args=(capture.live if action=='start' else capture.demo,),
                             daemon=False).start()
            return s.snapshot()

def ui(root,preview=False,no_browser=False):
    key=secrets.token_urlsafe(27)
    page=(HERE/'index.html').read_text(encoding='utf-8').replace('__FL_KEY__',key).encode()
    app=Controller(root,preview)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def data(self,status,obj,html=False):
            body=obj if html else json.dumps(obj,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(status)
            self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
        def do_GET(self):
            if self.headers.get('Host')==host and self.path=='/':self.data(200,page,True)
            else:self.data(404,{})
        def do_POST(self):
            if (self.headers.get('Host')!=host or self.headers.get('Origin') not in (None,origin)
                    or not secrets.compare_digest(self.headers.get('X-Felicia',''),key)):
                return self.data(403,{})
            try:
                n=int(self.headers.get('Content-Length','0'))
                if n<2 or n>1000:raise ValueError('Velikost požadavku.')
                args=json.loads(self.rfile.read(n))
                if not isinstance(args,dict):raise ValueError('Formát požadavku.')
                self.data(200,app.execute(self.path[1:],args))
            except (ValueError,TypeError,OSError) as exc:self.data(400,{'error':str(exc)})
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        server.timeout=.5
        host='127.0.0.1:'+str(server.server_port)
        origin='http://'+host
        print(origin+'/',flush=True)
        if not no_browser and not webbrowser.open(origin+'/'):
            print('Otevři uvedenou místní adresu v prohlížeči.',flush=True)
        try:
            while not app.closed:
                server.handle_request()
                if time.monotonic()-app.last>45:
                    if app.session and not app.session.done.is_set():app.session.stop.set()
                    break
        except KeyboardInterrupt:pass
        finally:
            app.closed=True
            if app.session:
                app.session.stop.set()
                app.session.done.wait(10)

def main():
    if sys.stdout and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    parser=argparse.ArgumentParser(description="Felicia Log C3 · místní diagnostika motoru 01")
    task=parser.add_mutually_exclusive_group()
    task.add_argument('--port',help='Výslovně zvolený port pro skutečné čtení')
    task.add_argument('--demo',action='store_true',help='Pouze ukázková data do CSV')
    task.add_argument('--replay',type=Path,help='Přečíst soubor prenos.txt offline')
    task.add_argument('--ports',action='store_true',help='Pouze vypsat sériové porty')
    task.add_argument('--preview',action='store_true',help='Webový náhled bez přístupu k portům')
    parser.add_argument('--profile',type=int,choices=list(PROFILES),default=0)
    parser.add_argument('--seconds',type=int,choices=range(5,601),metavar='5..600',default=30)
    parser.add_argument('--output',type=Path,default=log_root())
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if args.ports:
        print(json.dumps(capture.ports(),ensure_ascii=False));return 0
    if args.demo or args.replay is not None or args.port is not None:
        kind='DEMO' if args.demo else ('REPLAY' if args.replay is not None else 'AUTO')
        s=Session(args.output,kind,args.profile if not args.demo or args.profile else 2,'Neznámá',args.port or '',args.seconds)
        job=(lambda inst:capture.demo(inst,True)) if args.demo else (
            (lambda inst:capture.replay(inst,args.replay)) if args.replay is not None else capture.live)
        work=threading.Thread(target=s.run,args=(job,))
        work.start()
        try:
            while not s.done.wait(1):
                snap=s.snapshot()
                print(snap['samples'],snap['message'],flush=True)
        except KeyboardInterrupt:s.stop.set()
        work.join()
        print(s.reason,s.message,s.folder,flush=True)
        return 0 if s.reason in ('OK','STOP','DEMO','REPLAY') else 1
    ui(args.output,args.preview,args.no_browser)
    return 0
if __name__=='__main__':sys.exit(main())

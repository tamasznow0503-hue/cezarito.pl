"""Separate music delivery/production service. Never exposes provider URLs or tokens to customers."""
import os, json, time, threading, urllib.request, urllib.error, hmac, html, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import music_agent_provider as provider

SITE='https://cezarito-pl.onrender.com'
KEY=os.environ.get('CEZARITO_OPERATOR_KEY','')
OWNER=os.environ.get('AGENT_OWNER_CODE','')
STATE={'demo':'not_configured','production':'owner_authorization_required','provider_discovery':'checking'}

def check_provider():
    try:
        info=provider.diagnostics()
        STATE['provider_discovery']='ok'
        STATE['provider_registration']=info['registration_supported']
        print('PROVIDER_DISCOVERY PASS: '+json.dumps(info),flush=True)
    except Exception as e:
        STATE['provider_discovery']='failed'
        print('PROVIDER_DISCOVERY FAIL: '+type(e).__name__+(' HTTP '+str(e.code) if isinstance(e,urllib.error.HTTPError) else ''),flush=True)
LOCK=threading.RLock()
APPROVED_ORDER=None

def api(path, data=None, mp3=False):
    if not KEY: raise ValueError('operator_key_missing')
    headers={'Authorization':'Bearer '+KEY,'Accept':'application/json'}
    if data is not None:
        headers['Content-Type']='audio/mpeg' if mp3 else 'application/json'
    req=urllib.request.Request(SITE+path,data=data if mp3 else (json.dumps(data).encode() if data is not None else None),headers=headers)
    with provider.OPENER.open(req,timeout=45) as response:
        return json.loads(response.read(1024*1024))

def deliver(order_id, tracks, required=2):
    if not set(range(1,required+1)).issubset(tracks): raise ValueError('incomplete_tracks')
    tracks={n:tracks[n] for n in range(1,required+1)}
    for n,raw in tracks.items():
        result=api('/api/operator/orders/'+order_id+'/tracks/'+str(n),raw,True)
    if result.get('music_status')!='ready': raise ValueError('not_ready')

def demo():
    urls=[os.environ.get('DEMO_FILE_1',''),os.environ.get('DEMO_FILE_2','')]
    if not all(urls): return
    STATE['demo']='transferring'
    try:
        tracks={n:provider.fetch_mp3(url) for n,url in enumerate(urls,1)}
        for _ in range(12):
            try:
                order=api('/api/operator/demo',{})['order']
                deliver(order['id'],tracks)
                STATE['demo']='ready'
                print('DEMO_DELIVERY PASS: two original MP3 delivered; bytes='+str([len(tracks[n]) for n in (1,2)]),flush=True)
                return
            except (urllib.error.URLError,TimeoutError): time.sleep(5)
        raise ValueError('site_not_ready')
    except Exception as e:
        STATE['demo']='error'
        print('DEMO_DELIVERY FAIL: '+type(e).__name__+(' HTTP '+str(e.code) if isinstance(e,urllib.error.HTTPError) else ''),flush=True)

def production(order_id):
    try:
        orders=api('/api/operator/orders')['orders']
        x=next(o for o in orders if o['order']['id']==order_id and o['music_status']=='queued' and not o['tracks'])
        if provider.reserve(): raise ValueError('not_authorized')
        tracks=provider.generate(x['lyrics'],x['style'],order_id,lambda state:STATE.update(production=state),required=x.get('required_tracks',2))
        deliver(order_id,tracks,x.get('required_tracks',2))
        STATE['production']='ready'
        print('PRODUCTION_DELIVERY PASS',flush=True)
    except Exception as e:
        STATE['production']='error'
        print('PRODUCTION_DELIVERY FAIL: '+type(e).__name__,flush=True)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,body,typ='text/html; charset=utf-8'):
        raw=body.encode()
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; form-action 'self' https://suno.com https://*.suno.com; frame-ancestors 'none'; base-uri 'none'");self.end_headers()
        if self.command!='HEAD': self.wfile.write(raw)
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/health':
            return self.reply(200,json.dumps({'ok':True,**STATE,'connected':provider.connected(),'operator_key_configured':bool(KEY),'owner_code_configured':len(OWNER)>=20}),'application/json')
        if path=='/oauth/callback':
            q=parse_qs(urlsplit(self.path).query)
            try:
                provider.finish_auth(q.get('code',[''])[0],q.get('state',[''])[0]); STATE['production']='authorized'
                return self.reply(200,'Połączono konto produkcyjne. <a href="/owner">Wróć do panelu operatora</a>.')
            except Exception as e:
                STATE['production']='authorization_error'
                print('AGENT_AUTH FAIL: '+type(e).__name__,flush=True)
                return self.reply(400,'Nie udało się autoryzować. Sprawdź panel i logi.')
        if path=='/owner':
            return self.reply(200,'<!doctype html><html lang="pl"><meta charset="utf-8"><title>Operator Cezarito</title><h1>Zaplecze produkcyjne</h1><p>Stan: '+html.escape(STATE['production'])+'</p><form action="/authorize" method="post"><label>Kod właściciela <input type="password" name="key" required></label><button>Połącz konto produkcyjne</button></form><hr><form action="/produce" method="post"><label>Kod właściciela <input type="password" name="key" required></label><label>Numer zamówienia <input name="order" required pattern="TEST-[A-F0-9]{12}"></label><label><input name="approve" type="checkbox" value="yes" required> Zgadzam się na jedną generację dwóch piosenek oraz maksymalnie dwa kredyty pobrania.</label><button>Zrealizuj jedno zamówienie</button></form></html>')
        if path=='/': return self.reply(200,'CEZARITO — niezależny agent dostawczy')
        return self.reply(404,'Nie znaleziono')
    def do_POST(self):
        global APPROVED_ORDER
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=2048: return self.reply(400,'Nieprawidłowe dane')
            data=parse_qs(self.rfile.read(length).decode())
            key=data.get('key',[''])[0]
            if not OWNER or not hmac.compare_digest(key.encode(),OWNER.encode()): return self.reply(403,'Brak dostępu')
            if self.path=='/authorize':
                location=provider.start_auth(key,True)
                self.send_response(303); self.send_header('Location',location);self.send_header('Cache-Control','no-store');self.send_header('Content-Length','0');self.end_headers();return
            if self.path=='/produce':
                if not provider.connected() or data.get('approve',[''])[0]!='yes': return self.reply(403,'Wymagane połączenie i zgoda')
                import re
                order=data.get('order',[''])[0]
                if not re.fullmatch(r'TEST-[A-F0-9]{12}',order): return self.reply(400,'Nieprawidłowe zamówienie')
                with LOCK:
                    if APPROVED_ORDER is not None: return self.reply(409,'Jedno zamówienie już zatwierdzono')
                    APPROVED_ORDER=order
                STATE['production']='queued'
                threading.Thread(target=production,args=(order,),daemon=True).start()
                return self.reply(202,'Przyjęto zamówienie. <a href="/health">Stan produkcji</a>')
            return self.reply(404,'Nie znaleziono')
        except Exception as e:
            print('AGENT_REQUEST FAIL: '+type(e).__name__,flush=True)
            return self.reply(400,'Operacja nie powiodła się')

if __name__=='__main__':
    import subprocess,sys
    subprocess.run([sys.executable,'music_agent_selftest.py'],check=True,timeout=15)
    print('AGENT_SELFTEST PASS',flush=True)
    threading.Thread(target=check_provider,daemon=True).start()
    threading.Thread(target=demo,daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','10000'))),Handler).serve_forever()

"""Owner-authorized Suno MCP test bridge. No credentials are saved in source."""
import base64, hashlib, hmac, json, os, secrets, threading, time, urllib.request, urllib.error
from urllib.parse import urlsplit, urlencode, parse_qs

MCP_URL = 'https://api.suno.com/mcp'
CALLBACK = os.getenv('AGENT_PUBLIC_URL','https://cezarito-music-agent.onrender.com').rstrip('/') + '/oauth/callback'
LOCK = threading.RLock()
AUTH = {}
PENDING = {}
PAIR = os.getenv('AGENT_OWNER_CODE','')
PAIR_UNTIL = time.monotonic() + 3600
ATTEMPTS = []
GENERATION_USED = False
MAX_MP3 = 12 * 1024 * 1024

def announce():
    print('Suno owner setup:', 'configured' if PAIR else 'owner code missing',flush=True)

def connected():
    with LOCK:
        return bool(AUTH.get('access_token'))

def official(url):
    p=urlsplit(url)
    if p.scheme!='https' or p.username or p.password or p.port not in (None,443) or not (p.hostname=='suno.com' or (p.hostname or '').endswith('.suno.com')):
        raise ValueError('Nieprawidłowy adres usługi Suno.')
    return url

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

OPENER=urllib.request.build_opener(NoRedirect())

def request(url, data=None, form=False, token=None, timeout=20):
    official(url)
    headers={'Accept':'application/json','User-Agent':'CEZARITO-Test/3.0'}
    if token: headers['Authorization']='Bearer '+token
    if data is not None:
        headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
        data=(urlencode(data) if form else json.dumps(data)).encode()
    req=urllib.request.Request(url,data=data,headers=headers)
    with OPENER.open(req,timeout=timeout) as r:
        return json.loads(r.read(1024*1024))

def discover():
    resource=request('https://api.suno.com/.well-known/oauth-protected-resource/mcp')
    issuer=official(resource['authorization_servers'][0])
    p=urlsplit(issuer)
    base=p.scheme+'://'+p.netloc
    paths=[base+'/.well-known/oauth-authorization-server'+p.path,issuer.rstrip('/')+'/.well-known/oauth-authorization-server',issuer.rstrip('/')+'/.well-known/openid-configuration']
    for u in dict.fromkeys(paths):
        try:
            meta=request(u)
            if meta.get('issuer','').rstrip('/')!=issuer.rstrip('/'): continue
            for name in ('authorization_endpoint','token_endpoint'):
                official(meta[name])
            return meta,resource
        except Exception: continue
    raise ValueError('Suno nie udostępniło metadanych autoryzacji dla tego klienta.')

def oauth_scopes(meta,resource):
    # Ask only for scopes advertised by the provider. Owner consent remains required.
    supported=resource.get('scopes_supported') or meta.get('scopes_supported') or []
    wanted=('api:v0','credits:spend','download','library:read','library:write','offline_access')
    return [scope for scope in wanted if scope in supported]

def diagnostics():
    meta,resource=discover()
    return {'discovery':'ok','registration_supported':bool(meta.get('registration_endpoint')),'scopes':oauth_scopes(meta,resource),'pkce_s256':'S256' in meta.get('code_challenge_methods_supported',[])}

def start_auth(code, approved):
    global PAIR
    with LOCK:
        now=time.monotonic()
        ATTEMPTS[:]=[v for v in ATTEMPTS if v>now-60]
        if len(ATTEMPTS)>=5: raise ValueError('Zbyt wiele prób. Spróbuj później.')
        ATTEMPTS.append(now)
        if not approved or len(PAIR)<20 or not hmac.compare_digest(code.encode(),PAIR.encode()):
            raise ValueError('Nieprawidłowy lub wygasły kod parowania albo brak zgody.')
        for state,pending in list(PENDING.items()):
            if pending['until']<now: PENDING.pop(state,None)
        if AUTH or PENDING: raise ValueError('Połączenie już skonfigurowane lub rozpoczęte.')
    meta,resource=discover()
    reg=meta.get('registration_endpoint')
    if not reg: raise ValueError('Suno wymaga wcześniej zarejestrowanego klienta OAuth.')
    client=request(official(reg),{'client_name':'CEZARITO private test','redirect_uris':[CALLBACK],'grant_types':['authorization_code','refresh_token'],'response_types':['code'],'token_endpoint_auth_method':'none'})
    if not isinstance(client.get('client_id'),str) or client.get('token_endpoint_auth_method','none')!='none':
        raise ValueError('Suno nie przyznało obsługi publicznego klienta PKCE.')
    verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    state=secrets.token_urlsafe(32)
    params={'response_type':'code','client_id':client['client_id'],'redirect_uri':CALLBACK,'state':state,'code_challenge':challenge,'code_challenge_method':'S256','resource':MCP_URL}
    wanted=oauth_scopes(meta,resource)
    if wanted: params['scope']=' '.join(wanted)
    with LOCK:
        if AUTH or PENDING: raise ValueError('Parowanie zostało już rozpoczęte.')
        PENDING[state]={'meta':meta,'client':client,'verifier':verifier,'until':time.monotonic()+600}
        # The code remains server-only; expired or rejected OAuth attempts can be restarted.
    endpoint=meta['authorization_endpoint']
    return endpoint+('&' if '?' in endpoint else '?')+urlencode(params)

def finish_auth(code,state):
    with LOCK:
        p=PENDING.pop(state,None)
    if not p or p['until']<time.monotonic() or not code: raise ValueError('Autoryzacja wygasła lub została anulowana.')
    tok=request(p['meta']['token_endpoint'],{'grant_type':'authorization_code','client_id':p['client']['client_id'],'code':code,'redirect_uri':CALLBACK,'code_verifier':p['verifier'],'resource':MCP_URL},form=True)
    if not isinstance(tok.get('access_token'),str): raise ValueError('Suno nie zwróciło dostępu.')
    with LOCK:
        AUTH.update(tok)
        AUTH['meta']=p['meta']; AUTH['client']=p['client']
        AUTH['expires_at']=time.monotonic()+int(tok.get('expires_in',3600))
    # Verify the authorization without spending credits.
    try:
        c=MCPClient(); c.find('audio-create'); c.find('audio-download')
    except Exception:
        with LOCK: AUTH.clear()
        raise

def access_token():
    with LOCK:
        if not AUTH.get('access_token'): raise ValueError('Właściciel musi połączyć Suno.')
        if time.monotonic()+60>=AUTH['expires_at']:
            if not AUTH.get('refresh_token'): raise ValueError('Dostęp Suno wygasł.')
            tok=request(AUTH['meta']['token_endpoint'],{'grant_type':'refresh_token','client_id':AUTH['client']['client_id'],'refresh_token':AUTH['refresh_token'],'resource':MCP_URL},form=True)
            if not tok.get('access_token'): raise ValueError('Nie udało się odnowić dostępu.')
            AUTH.update(tok); AUTH['expires_at']=time.monotonic()+int(tok.get('expires_in',3600))
        return AUTH['access_token']

class MCPClient:
    def __init__(self):
        self.session=None; self.version='2025-11-25'; self.seq=0
        r=self.rpc('initialize',{'protocolVersion':self.version,'capabilities':{},'clientInfo':{'name':'CEZARITO test','version':'3.0'}})
        self.version=r['protocolVersion']
        self.rpc('notifications/initialized',{},notify=True)
        self.tools=[]
        params={}
        for _ in range(8):
            result=self.rpc('tools/list',params)
            self.tools.extend(result.get('tools',[]))
            if not result.get('nextCursor'): break
            params={'cursor':result['nextCursor']}
    def rpc(self,method,params,notify=False):
        self.seq+=1
        msg={'jsonrpc':'2.0','method':method,'params':params}
        if not notify: msg['id']=self.seq
        headers={'Authorization':'Bearer '+access_token(),'Content-Type':'application/json','Accept':'application/json, text/event-stream','MCP-Protocol-Version':self.version}
        if self.session: headers['Mcp-Session-Id']=self.session
        req=urllib.request.Request(MCP_URL,data=json.dumps(msg).encode(),headers=headers)
        with OPENER.open(req,timeout=65) as r:
            self.session=r.headers.get('Mcp-Session-Id') or self.session
            if notify: return {}
            if r.headers.get_content_type()=='text/event-stream':
                data=[]
                for line in r:
                    line=line.decode('utf-8').rstrip('\r\n')
                    if line.startswith('data:'): data.append(line[5:].lstrip())
                    elif not line and data:
                        event=json.loads('\n'.join(data)); data=[]
                        if event.get('id')==self.seq: break
                else: raise ValueError('Brak odpowiedzi MCP.')
            else: event=json.loads(r.read(2*1024*1024))
        if event.get('error'): raise ValueError('Suno MCP odrzuciło operację.')
        return event['result']
    def find(self,name):
        key=name.replace('-','_')
        for t in self.tools:
            n=t['name'].replace('-','_')
            if n in (key,'suno_'+key,'suno__'+key): return t
        raise ValueError('Suno MCP nie udostępniło wymaganej funkcji: '+name)
    def call(self,name,args):
        t=self.find(name)
        result=self.rpc('tools/call',{'name':t['name'],'arguments':args})
        if result.get('isError'): raise ValueError('Suno MCP zgłosiło błąd.')
        obj=result.get('structuredContent')
        if isinstance(obj,dict) and obj: return obj
        for part in result.get('content',[]):
            if part.get('type')=='text':
                try:
                    obj=json.loads(part['text'])
                    if isinstance(obj,dict): return obj
                except (ValueError,KeyError): pass
        raise ValueError('Nieznany format odpowiedzi Suno.')

def fetch_mp3(url):
    p=urlsplit(url)
    host=p.hostname or ''
    if p.scheme!='https' or p.username or p.password or p.port not in (None,443) or not (host.endswith('.suno.com') or host.endswith('.suno.ai') or host=='suno-data-uploads.s3.amazonaws.com'):
        raise ValueError('Nieznany adres pliku MP3.')
    with OPENER.open(urllib.request.Request(url,headers={'User-Agent':'CEZARITO-Test/3.0'}),timeout=45) as r:
        raw=r.read(MAX_MP3+1)
    if not 1000<len(raw)<=MAX_MP3 or not (raw.startswith(b'ID3') or raw[0]==255):
        raise ValueError('Suno nie zwróciło prawidłowego MP3.')
    return raw

def reserve():
    global GENERATION_USED
    with LOCK:
        if not AUTH.get('access_token'): return 'Właściciel musi połączyć Suno.'
        if GENERATION_USED: return 'Limit jednej generacji na test został wykorzystany.'
        GENERATION_USED=True
        return ''

def generate(lyrics,style,order_id,on_status,required=2):
    if required not in (1,2): raise ValueError('Nieprawidłowa liczba nagrań.')
    """One idempotent generation, then two permitted downloads. No automatic extra spend."""
    c=MCPClient()
    on_status('generating')
    result=c.call('audio-create',{'lyrics':lyrics[:5000],'style':style[:1000],'title':'Muzyczny prezent CEZARITO','idempotency_key':order_id})
    ids=result.get('clip_ids')
    if not isinstance(ids,list) or len(ids)!=2 or not all(isinstance(v,str) for v in ids):
        raise ValueError('Suno nie zwróciło dwóch identyfikatorów utworów.')
    deadline=time.monotonic()+480
    for clip_id in ids[:required]:
        while time.monotonic()<deadline:
            info=c.call('audio-wait',{'id':clip_id,'until':'complete'})
            if info.get('status')=='complete': break
            if info.get('status')=='error': raise ValueError('Generowanie Suno nie powiodło się.')
            time.sleep(3)
        else: raise ValueError('Przekroczono czas generowania.')
    on_status('downloading')
    tracks={}
    for n,clip_id in enumerate(ids[:required],1):
        while time.monotonic()<deadline:
            result=c.call('audio-download',{'id':clip_id,'format':'mp3'})
            if result.get('status')=='requires_credit':
                result=c.call('audio-download',{'id':clip_id,'format':'mp3','confirm':True})
            if result.get('status')=='ok' and result.get('url'):
                tracks[n]=fetch_mp3(result['url']); break
            if result.get('status')!='processing': raise ValueError('Suno odmówiło pobrania MP3.')
            time.sleep(3)
        else: raise ValueError('Przekroczono czas pobierania.')
    return tracks

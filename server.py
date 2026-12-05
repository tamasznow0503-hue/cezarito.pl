"""CEZARITO: small HTTPS-hostable demo backend; no secrets in frontend."""
import os, json, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Lock
from time import monotonic

import httpx
from elevenlabs import ElevenLabs
from elevenlabs.core.api_error import ApiError


ROOT=Path(__file__).resolve().parent
OCCASIONS={'Urodziny','Imieniny','Rocznica','Wesele','Kolęda','Inna okazja','Ślub','Matura','Święta'}
MUSIC_LOCK=Lock()
LAST_MUSIC_REQUEST=0.0
MUSIC_COOLDOWN_SECONDS=60
MAX_MUSIC_AUDIO_BYTES=20*1024*1024
SYSTEM='''Jesteś Cezarito, serdecznym, błyskotliwym, ciepłym polskim gospodarzem radiowym. Twoim zadaniem jest stworzyć niezwykle osobistą, śpiewalną piosenkę z życzeniami. Rozmawiasz naturalnie, po polsku, po jednym krótkim pytaniu na raz. Zawsze pamiętasz wybraną okazję i nigdy nie pytasz ponownie o okazję, jeśli już ją znasz. Nie pytaj o styl muzyczny, chyba że użytkownik sam chce go wskazać: dobierz sam. Zbierz imię odbiorcy, relację, istotne wspomnienie lub cechę, emocję/przesłanie i ewentualnie szczegół okazji (np. wiek, liczba lat, imiona pary; kolęda: komu dedykowana i jaki charakter świąteczny). Jeśli użytkownik poda wszystko od razu, nie przeciągaj rozmowy. Nie wymyślaj faktów osobistych. Po uzyskaniu wystarczających danych zapytaj krótko głosowo o potwierdzenie: 'Mam już wszystko. Mam stworzyć piosenkę?'. Gdy użytkownik potwierdzi, napisz pełny oryginalny tekst z tytułem, 2 zwrotkami, refrenem powtarzanym, mostem i finałem, bez metakomentarzy, a także krótki opis stylu muzycznego. Nie obiecuj gotowego nagrania. Dla kolędy i świąt zachowaj świąteczny charakter i nie wprowadzaj elementów urodzinowych; dla ślubu skup się na parze i ich relacji, a dla matury na osiągnięciu i dalszych planach. Odpowiadaj WYŁĄCZNIE jako obiekt JSON z polami: reply (krótka wypowiedź dla głosu), ready (boolean: czy tekst już powstał), lyrics (pełny tekst lub pusty string), style (opis muzyczny lub pusty string). W 'reply' po wygenerowaniu powiedz 'Gotowe! Napisałem Twoją wyjątkową piosenkę. Tekst jest na ekranie.' Pisz naturalnie, bez emoji w wypowiedziach.'''


def ask_ai(occasion, history):
    key=os.environ.get('OPENAI_API_KEY','').strip()
    if not key: return None, 'Brak klucza OPENAI_API_KEY na serwerze. Tryb AI nie jest jeszcze aktywny.'
    messages=[{'role':'system','content':SYSTEM+' Wybrana okazja: '+occasion+'.'}]
    for item in history[-24:]:
        if isinstance(item,dict) and item.get('role') in ('user','assistant') and isinstance(item.get('content'),str):
            messages.append({'role':item['role'],'content':item['content'][:2500]})
    body=json.dumps({'model':os.environ.get('OPENAI_MODEL','gpt-4o-mini'),'messages':messages,'response_format':{'type':'json_object'},'temperature':0.75,'max_tokens':2100}).encode()
    req=urllib.request.Request('https://api.openai.com/v1/chat/completions',data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=65) as r: result=json.load(r)
        content=result['choices'][0]['message']['content']
        obj=json.loads(content)
        return {'reply':str(obj.get('reply',''))[:1500],'ready':bool(obj.get('ready',False)),'lyrics':str(obj.get('lyrics',''))[:12000],'style':str(obj.get('style',''))[:1200]},None
    except urllib.error.HTTPError as e:
        return None, 'Usługa AI zwróciła błąd HTTP '+str(e.code)+'. Sprawdź klucz i dostęp do modelu.'
    except Exception:
        return None,'Nie udało się połączyć z AI. Spróbuj ponownie.'


def music_style_tags(style):
    normalized=style.casefold()
    tags=['Polish-language vocals','clear lead vocals','melodic pop','memorable chorus','warm','emotional']
    mappings=[(('rock',),'rock'),(('folk','ludow'),'folk'),(('jazz',),'jazz'),(('dance','tanecz'),'dance-pop'),(('akustycz','gitara'),'acoustic guitar'),(('elektron','synth'),'electronic pop'),(('rap','hip-hop'),'hip hop'),(('ballad','balladow'),'ballad'),(('reggae',),'reggae'),(('country',),'country'),(('energet','szybk'),'upbeat'),(('spokoj','woln'),'gentle'),(('romantycz','romant'),'romantic'),(('wesel','urodzin','świąte'),'celebratory')]
    for words,tag in mappings:
        if any(word in normalized for word in words) and tag not in tags:tags.append(tag)
    return tags[:20]

def build_music_plan(lyrics,style):
    return {'chunks':[{'text':lyrics,'duration_ms':120000,'positive_styles':music_style_tags(style),'negative_styles':[],'context_adherence':'high'}]}

class MusicAudioTooLarge(Exception):
    pass

def generate_music(lyrics,style):
    client=ElevenLabs(api_key=os.environ['ELEVENLABS_API_KEY'].strip())
    stream=client.music.compose(composition_plan=build_music_plan(lyrics,style),model_id='music_v2_5')
    audio=bytearray()
    for chunk in stream:
        if chunk:
            if len(audio)+len(chunk)>MAX_MUSIC_AUDIO_BYTES:raise MusicAudioTooLarge()
            audio.extend(chunk)
    return bytes(audio)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.path=='/health':
            return self.send_json(200,{'ok':True,'ai_configured':bool(os.environ.get('OPENAI_API_KEY')),'music_configured':bool(os.environ.get('ELEVENLABS_API_KEY','').strip())})
        return super().do_GET()
    def send_json(self,status,data):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path=='/api/music':
            return self.handle_music()
        if self.path!='/api/chat':return self.send_json(404,{'error':'Nie znaleziono'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<40000:return self.send_json(413,{'error':'Zbyt długa wiadomość'})
            data=json.loads(self.rfile.read(length)); occasion=data.get('occasion','Inna okazja');history=data.get('history',[])
            if occasion not in OCCASIONS or not isinstance(history,list):raise ValueError()
        except Exception:return self.send_json(400,{'error':'Nieprawidłowe dane'})
        result,error=ask_ai(occasion,history)
        if error:return self.send_json(503,{'error':error})
        return self.send_json(200,result)


    def handle_music(self):
        global LAST_MUSIC_REQUEST
        try:length=int(self.headers.get('Content-Length','0'))
        except ValueError:return self.send_json(400,{'error':'Nieprawidłowy rozmiar żądania'})
        if not 0<length<40000:return self.send_json(413,{'error':'Zbyt długa wiadomość'})
        try:data=json.loads(self.rfile.read(length))
        except (json.JSONDecodeError,UnicodeDecodeError):return self.send_json(400,{'error':'Nieprawidłowe dane'})
        if not isinstance(data,dict):return self.send_json(400,{'error':'Nieprawidłowe dane'})
        lyrics=data.get('lyrics');style=data.get('style','')
        if not isinstance(lyrics,str) or not isinstance(style,str):return self.send_json(400,{'error':'Nieprawidłowe dane'})
        lines=[line.strip() for line in lyrics.splitlines() if line.strip()]
        if not lines or len(lyrics)>6132 or len(lines)>30 or any(len(line)>200 for line in lines):return self.send_json(400,{'error':'Tekst piosenki jest za długi. Skróć go i spróbuj ponownie.'})
        if len(style)>1200:return self.send_json(400,{'error':'Opis stylu jest za długi.'})
        if not os.environ.get('ELEVENLABS_API_KEY','').strip():return self.send_json(503,{'error':'Generowanie muzyki nie jest skonfigurowane na serwerze.'})
        if not MUSIC_LOCK.acquire(blocking=False):return self.send_json(429,{'error':'Trwa już generowanie muzyki. Spróbuj ponownie za chwilę.'})
        try:
            now=monotonic()
            if now-LAST_MUSIC_REQUEST<MUSIC_COOLDOWN_SECONDS:return self.send_json(429,{'error':'Odczekaj chwilę przed wygenerowaniem kolejnego utworu.'})
            LAST_MUSIC_REQUEST=now
            try:audio=generate_music('\n'.join(lines),style)
            except ApiError as error:
                status=getattr(error,'status_code',None)
                print('ElevenLabs music API error: HTTP '+str(status or 'unknown'),flush=True)
                if status==401:message='Klucz ElevenLabs jest nieprawidłowy. Sprawdź konfigurację serwera.'
                elif status==429:message='ElevenLabs odrzuciło żądanie z powodu limitu lub braku kredytów.'
                elif status==422:message='ElevenLabs nie przyjęło tekstu lub parametrów utworu.'
                else:message='ElevenLabs nie mogło wygenerować muzyki. Spróbuj ponownie.'
                return self.send_json(502,{'error':message})
            except httpx.RequestError as error:
                print('ElevenLabs connection error: '+type(error).__name__,flush=True)
                return self.send_json(502,{'error':'Nie udało się połączyć z ElevenLabs. Spróbuj ponownie.'})
            except MusicAudioTooLarge:
                print('ElevenLabs returned audio over the configured size limit',flush=True)
                return self.send_json(502,{'error':'Wygenerowany plik jest zbyt duży. Spróbuj krótszego tekstu.'})
            if not audio:return self.send_json(502,{'error':'ElevenLabs zwróciło pusty plik audio.'})
            self.send_response(200)
            self.send_header('Content-Type','audio/mpeg')
            self.send_header('Content-Disposition','attachment; filename=\"piosenka.mp3\"')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(audio)))
            self.end_headers();self.wfile.write(audio)
        finally:MUSIC_LOCK.release()

if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'))
    print('CEZARITO http://localhost:'+str(port),flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()

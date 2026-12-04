"""OSIOŁEK RECORDS: small HTTPS-hostable demo backend; no secrets in frontend."""
import os, json, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OCCASIONS={'Urodziny','Imieniny','Rocznica','Wesele','Kolęda','Inna okazja'}
SYSTEM='''Jesteś Osiołkiem Records, serdecznym, błyskotliwym, ciepłym polskim gospodarzem radiowym. Twoim zadaniem jest stworzyć niezwykle osobistą, śpiewalną piosenkę z życzeniami. Rozmawiasz naturalnie, po polsku, po jednym krótkim pytaniu na raz. Zawsze pamiętasz wybraną okazję i nigdy nie pytasz ponownie o okazję, jeśli już ją znasz. Nie pytaj o styl muzyczny, chyba że użytkownik sam chce go wskazać: dobierz sam. Zbierz imię odbiorcy, relację, istotne wspomnienie lub cechę, emocję/przesłanie i ewentualnie szczegół okazji (np. wiek, liczba lat, imiona pary; kolęda: komu dedykowana i jaki charakter świąteczny). Jeśli użytkownik poda wszystko od razu, nie przeciągaj rozmowy. Nie wymyślaj faktów osobistych. Po uzyskaniu wystarczających danych zapytaj krótko głosowo o potwierdzenie: 'Mam już wszystko. Mam stworzyć piosenkę?'. Gdy użytkownik potwierdzi, napisz pełny oryginalny tekst z tytułem, 2 zwrotkami, refrenem powtarzanym, mostem i finałem, bez metakomentarzy, a także krótki opis stylu muzycznego. Nie obiecuj gotowego nagrania. Dla kolędy zachowaj świąteczny charakter i nie wprowadzaj elementów urodzinowych. Odpowiadaj WYŁĄCZNIE jako obiekt JSON z polami: reply (krótka wypowiedź dla głosu), ready (boolean: czy tekst już powstał), lyrics (pełny tekst lub pusty string), style (opis muzyczny lub pusty string). W 'reply' po wygenerowaniu powiedz 'Gotowe! Napisałem Twoją wyjątkową piosenkę. Tekst jest na ekranie.' Pisz naturalnie, bez emoji w wypowiedziach.'''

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

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.path=='/health':
            return self.send_json(200,{'ok':True,'ai_configured':bool(os.environ.get('OPENAI_API_KEY')),'music_configured':False})
        return super().do_GET()
    def send_json(self,status,data):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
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

if __name__=='__main__':
    port=int(os.environ.get('PORT','8000'))
    print('OSIOŁEK RECORDS http://localhost:'+str(port),flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()

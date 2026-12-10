"""Isolated HTTP regression test. Fixture is a locally encoded 440 Hz tone, not a song."""
import base64, json, http.client, threading, hashlib, secrets
import server
def main():
    server.STORE_ENABLED=False
    server.MODE='demo'
    # Test real-mode intake without upstream calls, then use demo for payment tests.
    from unittest.mock import patch
    server.MODE='ai'
    history=[]
    with patch.object(server.urllib.request,'urlopen',side_effect=AssertionError('Intake must not call OpenAI')):
        for i,message in enumerate(['Rozpocznij rozmowę o wybranej okazji.','Test','Przyjaciel','Muzyka','Wszystkiego najlepszego']):
            history.append({'role':'user','content':message})
            response=server.ask_ai('Urodziny',history)
            assert not response['ready'] and response['reply']==server.QUESTIONS[i], ('intake stage',i)
            history.append({'role':'assistant','content':json.dumps(response,ensure_ascii=False)})
    print('CHAT_SELFTEST PASS: five AI-mode intake questions without upstream dependency',flush=True)
    history.append({'role':'user','content':'Tak, przygotuj proszę dla mnie tekst piosenki'})
    import io
    fake_song='[Zwrotka 1]\nDziś dla Testu świat się śmieje\nMuzyka płynie przez nasz dom\nPrzyjaciel daje nam nadzieję\nNiech dobry los otacza go\n[Refren]\nNiech każdy dzień przynosi radość\nNiech spełnią się życzenia dziś'
    def completion(content):
        return io.BytesIO(json.dumps({'choices':[{'message':{'content':content},'finish_reason':'stop'}]}).encode())
    with patch.object(server.urllib.request,'urlopen',side_effect=[completion('{"lyrics":""}'),completion(fake_song)]):
        result=server.ask_ai('Urodziny',history)
        assert result['ready'] and result['lyrics']==fake_song
    print('LYRIC_RETRY_SELFTEST PASS: empty JSON then complete plain-text song',flush=True)
    import os
    if os.getenv('CEZARITO_AI_SMOKE_TEST')=='1' and server.KEY:
        try:
            real=server.ask_ai('Urodziny',history)
            assert real['ready'] and len(real['lyrics'])>40
            print('LYRIC_LIVE_SELFTEST PASS: real personalized lyrics from OpenAI',flush=True)
        except Exception as e:
            print('LYRIC_LIVE_SELFTEST FAIL: '+type(e).__name__,flush=True)
    server.MODE='demo'
    server.PASSWORD=secrets.token_urlsafe(24)
    server.OPERATOR_KEY=secrets.token_urlsafe(32)
    server.SESSIONS.clear()
    raw=base64.b64decode('//NAxAAUaIZwF1gYAH/koCY6Y6Y6Q6Ram8DugqQtmYTm2JzqdZm1IKGpu47uRiGH8fyMRiksO4GBgYsH3iAEAQy4f6N3L+GOA38Mcv7gxEAJg/kwQdgM/3flw+CAY0psRFDCBgMCAQD/80LECRbJcp2fmmgCAAAYEmFpP3JeJZIRRYYNIQbMBLQLTFsia1IAE+jInomIlv4W4FqBWvyRHqPUy/xzDDE0eo9f/Mi8XjEul1L//LxJGJdLpkXi8d/yoSBoShIGitUfbeS664fulqv/80DECRLAVkh/3gAA0AUAAwAQcDAbBQMFUBIwOQsjELDeNlMkkxFgzygJRIowAwCFfsRdqVzuy1aBdUV5G7W7/xX/ryv/2fv2L/2f//3uN6Iqo/963BRjDSrRa0mEYAoAFmpDDQgapP/zQsQZESBKJFTn9EB4E3siorYspzFeeQ8zqero+jQfU/+VVWT/Xtl7dhCk48wzei6xFG531dr5tYDZhKmP3rdZ6TI/eTSYagBMAbAFjXOSGEHxhoSzaE0dgIyISTZqN37+uhnfqrvd/P/zQMQwEgBKIPTn9EBUneezadmkextq9DHjiHsHpzDf/RY9NJv9Y6mWFGQllhYA0TjABQAAwDYA3OIQNwjngcOKkzW+k0/XFd6qy9lFFR1OKenuyer2X7+rlrpzubSzWdi7Nl2IP33a//NCxEMRQE4UAO/2QIpoYT8f3QM9Mf5qLnJCgIABMArAMjdnTTE4UEEhlSTyyKwEWWqW7fQ/18jVTTw6Kso7KkNzvSwp6vyW27qXcKXNrXVyLuhlCgy/X5XWfGBFBMZc1IYBAARgFQBy//NAxFoRWEoYIu/2QG6mHIRwgOHDSvXmkNtUu1O3/s+3erf+PZ7qmjXNb9KareK7hagBzzdGzZ03e3+vrszFwAEaWRNZoqBUwQRLGVOSqUwCQEj8PfvCblIwNO2hjY+dv0VfXbf/do//80LEbxFo+hgi/sRk9g3//b/Zq/a6x//+rWp/5GwBHgwAoAKBoBKYDIDRjIIGYMqComEIBaRhaAA4al4UlGFtgapgkAJ8YGEA+GA6AHhgCYBmTABysokAFrEln//8//93+v+39X/21RD/80DEhQ2YRi20P7Ikkko42hHAgYwFQWEIhBAOEwQNTPugNLl0xvMTCxDMGC06EGAgJndAiY5C4sLDBYGilfofSbJ7LlpN+l7n/gqcRBBwjcWmty7/8T0X6mGwW5DVut///q7lDN3Agf/zQsSpEwhaIAFfAAArv7KZ2Jf///+1iGWXwy/cYg+tTXdY2cf/////38oocoYvQ0csnuVhE0k384EQuBAIhp5f/49CEHSQTAERnQaSBAlHzNE6RV+ZInaZsCzQvcWSLbK6epBMWmR+hf/zQMS4JPmiaFGcyACyldrEX5hEECIiqWjIyPuaXPfWs2m1rW/WVvsrVtZs09wNB36zolDSgaUDVUxBTUUzLjEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//NCxH8T2QHIAdhgAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV',validate=True)
    assert len(raw)==1254 and hashlib.sha256(raw).hexdigest()=='1974759603b89e3f2ea98a531da02cdaf32b29956713953a7d035ba07aa89b2b' and server.valid_mp3(raw), 'fixture'
    httpd=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    def req(path,data=None,token='',expected=200,mp3=False):
        headers={}
        if token: headers['Authorization']='Bearer '+token
        if data is not None:
            headers['Content-Type']='audio/mpeg' if mp3 else 'application/json'
        conn=http.client.HTTPConnection('127.0.0.1',httpd.server_port,timeout=5)
        try:
            conn.request('GET' if data is None else 'POST',path,body=None if data is None else data if mp3 else json.dumps(data).encode(),headers=headers)
            response=conn.getresponse()
            body=response.read()
            assert response.status==expected, (path,response.status,expected)
            if response.getheader('Content-Type','').startswith('application/json'): return json.loads(body)
            return body,response.getheader('Content-Type')
        finally: conn.close()
    try:
        assert req('/health')['version']=='4.0'
        assert req('/health?probe=1')['ok']
        conn=http.client.HTTPConnection('127.0.0.1',httpd.server_port,timeout=5)
        try:
            conn.request('HEAD','/health?probe=1'); response=conn.getresponse()
            assert response.status==200 and response.version==11 and response.read()==b''
            assert response.getheader('X-Content-Type-Options')=='nosniff'
            conn.request('GET','/health'); response=conn.getresponse()
            assert response.status==200 and json.loads(response.read())['ok']
            conn.request('POST','/api/chat',body=b'',headers={'Content-Type':'application/json'});response=conn.getresponse()
            assert response.status==400 and response.getheader('Connection')=='close';response.read()
        finally: conn.close()
        print('HTTP_SELFTEST PASS: HTTP/1.1 reuse, HEAD, empty request, headers',flush=True)
        for path in ('/server.py','/README.txt','/.env','/.git/config','/music_agent.py'): req(path,expected=404)
        req('/api/start',{'occasion':'Urodziny','password':'wrong'},expected=403)
        req('/api/chat',{'message':'test'},expected=401)
        print('SECURITY_SELFTEST PASS: source denylist, password, unauthorized session, health query',flush=True)
        req('/suno/connect',expected=404)
        token=req('/api/start',{'occasion':'Urodziny','password':server.PASSWORD})['token']
        for i,message in enumerate(['Rozpocznij rozmowę o wybranej okazji.','Test','Przyjaciel','Muzyka','Wszystkiego najlepszego','tak']):
            result=req('/api/chat',{'message':message,'turn_id':i},token)
            assert req('/api/chat',{'message':message,'turn_id':i},token)==result
        print('CHAT_RETRY_SELFTEST PASS: six turns, identical responses on repeated request',flush=True)
        assert result['ready']
        order=req('/api/checkout',{'package':'premium'},token)
        oid=order['id']
        args={'order_id':oid}
        assert req('/api/pay-test',args,token)['music_status']=='queued'
        req('/api/operator/orders',expected=403)
        assert any(x['order']['id']==oid for x in req('/api/operator/orders',token=server.OPERATOR_KEY)['orders'])
        path='/api/operator/orders/'+oid+'/tracks/'
        req(path+'1',raw,'wrong',403,True)
        req(path+'1',b'x'*1254,server.OPERATOR_KEY,400,True)
        req('/api/music-audio',{**args,'track':1},token,409)
        assert req(path+'1',raw,server.OPERATOR_KEY,mp3=True)['music_status']=='queued'
        assert req(path+'2',raw,server.OPERATOR_KEY,mp3=True)['music_status']=='ready'
        state=req('/api/music-status',args,token)
        assert state['music_status']=='ready' and state['tracks']==[1,2]
        for n in (1,2):
            got,content_type=req('/api/music-audio',{**args,'track':n},token)
            assert content_type=='audio/mpeg' and got==raw
        other=req('/api/start',{'occasion':'Urodziny','password':server.PASSWORD})['token']
        req('/api/music-audio',{**args,'track':1},other,403)
        token2=req('/api/start',{'occasion':'Urodziny','password':server.PASSWORD})['token']
        for message in ['Rozpocznij rozmowę o wybranej okazji.','Test','Przyjaciel','Muzyka','Wszystkiego najlepszego','tak']:
            result=req('/api/chat',{'message':message},token2)
        assert result['ready']
        standard=req('/api/checkout',{'package':'standard'},token2)
        args2={'order_id':standard['id']}
        assert req('/api/pay-test',args2,token2)['required_tracks']==1
        path2='/api/operator/orders/'+standard['id']+'/tracks/'
        req(path2+'2',raw,server.OPERATOR_KEY,400,True)
        assert req(path2+'1',raw,server.OPERATOR_KEY,mp3=True)['music_status']=='ready'
        got,content_type=req('/api/music-audio',{**args2,'track':1},token2)
        assert got==raw and content_type=='audio/mpeg'
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as tmp:
            server.STORE_PATH=str(pathlib.Path(tmp)/'orders.sqlite3')
            server.STORE_ENABLED=True
            key2=server.session_key(token2)
            server.persist(key2,server.SESSIONS[key2])
            server.SESSIONS.clear()
            server.restore_orders()
            got,content_type=req('/api/music-audio',{**args2,'track':1},token2)
            assert got==raw and content_type=='audio/mpeg'
            server.STORE_ENABLED=False
        print('MP3_SELFTEST PASS: standard and premium, SQLite restore, order, simulated payment, operator authorization, invalid audio rejected, two MP3 uploads, both downloads identical, cross-session denied; bytes='+str(len(raw))+' sha256='+hashlib.sha256(raw).hexdigest(),flush=True)
    finally:
        httpd.shutdown()
        httpd.server_close()
if __name__=='__main__':
    main()

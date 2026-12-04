OSIOŁEK RECORDS — TEST ANDROID + PRAWDZIWE OPENAI

To NIE jest samodzielny plik HTML. Aby mikrofon i OpenAI działały na Androidzie, trzeba opublikować cały folder na serwerze HTTPS i ustawić klucz API po stronie serwera.

1. Umieść folder w prywatnym repozytorium GitHub (nie umieszczaj tam klucza API).
2. Utwórz usługę Web Service na Render.com (lub innym hostingu Pythona).
3. Build command: (puste; tylko standardowa biblioteka Python)
   Start command: python server.py
4. W panelu hostingu dodaj zmienną środowiskową OPENAI_API_KEY = Twój klucz API OpenAI.
   Opcjonalnie OPENAI_MODEL = gpt-4o-mini.
5. Otwórz przydzielony przez hosting adres https://... w Chrome na Androidzie.
6. Zezwól na mikrofon. Kliknij okazję lub duży mikrofon, odpowiadaj głosowo.

Bez OPENAI_API_KEY zobaczysz stronę, ale AI nie będzie odpowiadać.
To wersja testowa: AI pisze tekst piosenki, NIE generuje jeszcze pliku audio przez Lyria/Suno.
Głos osiołka to syntezator telefonu (nie jest to sklonowany głos właściciela).
Chrome Android SpeechRecognition bywa niedostępne lub niestabilne; wtedy strona pokazuje awaryjne pole odpowiedzi.
Wersja demo nie ma jeszcze ochrony przed nadużyciami, limitów użytkowników, ani kont — nie publikuj jej szeroko bez dodatkowych zabezpieczeń i kontroli kosztów API.

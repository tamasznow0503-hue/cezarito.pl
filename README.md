# CEZARITO 4.0 — test dostawy MP3

Serwis https://cezarito-pl.onrender.com. Płatności pozostają symulowane. Po zamówieniu operator odbiera tekst i styl przez GET /api/operator/orders, a następnie przesyła rzeczywiste bajty MP3 przez POST /api/operator/orders/{order_id}/tracks/{1|2} z Content-Type: audio/mpeg. Oba endpointy wymagają Authorization: Bearer z CEZARITO_OPERATOR_KEY ustawionym wyłącznie na Render. Nie podawaj klucza klientom ani nie zapisuj w repozytorium. Limit 12 MiB na plik. Po otrzymaniu dwóch plików klient odtwarza i pobiera MP3 z własnej sesji. Żadna zewnętrzna usługa muzyczna nie jest wywoływana przez stronę.

Ograniczenia prototypu: dane sesji i nagrania w pamięci, reset przy restarcie, czas sesji 24h od ostatniej aktywności, limit 96 MiB łącznie, dwie wersje w każdym zamówieniu testowym. Przed produkcją potrzebne trwałe prywatne przechowywanie, prawdziwe płatności, pełna walidacja/dekodowanie audio i odzyskiwanie zamówień.

## Osobny agent produkcyjny — konfiguracja testowa

Agent działa poza serwisem klienta. Nie należy zmieniać polecenia startowego istniejącej strony ani udostępniać kluczy i adresów pobierania w jej HTML. Kod agenta: `music_agent.py`, klient dostawcy: `music_agent_provider.py`.

W panelu Render utwórz osobną usługę Python z tego repozytorium (branch `main`), po zapoznaniu się z ograniczeniami planu i ewentualnymi opłatami. Build Command: `python -m py_compile music_agent.py music_agent_provider.py`. Start Command: `python music_agent.py`. Przed uruchomieniem skonfiguruj prywatne zmienne środowiskowe:

- `CEZARITO_OPERATOR_KEY`: identyczna wartość jak w istniejącej usłudze Cezarito; traktuj jak hasło.
- `AGENT_OWNER_CODE`: nowy losowy sekret o co najmniej 32 znakach.
- `AGENT_PUBLIC_URL`: rzeczywisty publiczny adres HTTPS agenta, bez końcowego ukośnika; callback OAuth to `/oauth/callback`.

Nie kopiuj tokenu zalogowanego ChatGPT ani ciasteczek sesji. Właściciel otwiera `/owner` na adresie agenta, podaje kod właściciela i przechodzi przez oficjalną autoryzację Suno. Jeśli rejestracja klienta lub udzielenie uprawnień zostanie odrzucone, skontaktuj się z Suno; nie obchodź zabezpieczeń dostawcy. `/health` pokazuje stan, bez ujawniania tokenów. Dopiero po autoryzacji wybierz jedno rzeczywiste zamówienie testowe i wyraź zgodę na generację i maksymalnie dwa pobrania. Log `PRODUCTION_DELIVERY PASS` oznacza, że API strony potwierdziło przyjęcie dwóch plików; następnie sprawdź odsłuch i pobranie w sesji klienta. 

Dokumentacja dostawcy: https://suno.com/mcp oraz https://help.suno.com/en/articles/14551425.

**Status:** kod agenta jest prototypem, jego osobne wdrożenie i autoryzacja nie są potwierdzone. Wersja testowa pozwala na jedno zatwierdzone zamówienie na proces; nie jest automatycznym workerem gotowym do nieograniczonego ruchu. Utrwalenie sesji OAuth, kolejki i plików, bezpieczne ponawianie prób, limity kredytów i realne płatności wymagają dalszych prac. Nie używaj tego prototypu do pobierania prawdziwych płatności.

## Aktualizacja pakietów i zapisu

Standard wymaga jednego pliku, Premium/Royal dwóch. Nagrania oraz opłacone testowo zamówienia są zapisywane w SQLite, klucz sesji jest haszowany. Odzyskiwanie po restarcie procesu jest testowane automatycznie. Domyślna baza `/tmp/cezarito-orders.sqlite3` pozostaje nietrwała w przypadku wymiany instancji Render. Dopiero ustawienie `CEZARITO_STORE_PATH` na faktycznie zamontowanym trwałym woluminie zapewni trwałość między wdrożeniami. Okres przechowywania zamówień testowych: do 7 dni. Płatności pozostają symulowane. Agent nadal wymaga osobnego zatwierdzonego wdrożenia i autoryzacji.

### Wznawianie zamówień
Po płatności testowej identyfikator i token zamówienia zapisywane są w sessionStorage (tej samej karcie przeglądarki), bez zapisu hasła i bez tekstu. Przycisk „Wróć do ostatniego zamówienia” odtwarza stan po odświeżeniu. Brak zamówienia po wymianie nietrwałej instancji pozostaje możliwy. Nie składać ponownie płatności bez sprawdzenia numeru. Status i odczyt nagrań nadal wymagają tokenu sesji.

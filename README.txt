CEZARITO 2.0 — prototyp testowy, nie sklep produkcyjny

1. TEST BEZ KOSZTÓW
Rozpakuj ZIP. W katalogu zawierającym server.py uruchom Python 3.10+:
  python server.py
Na Windows można też użyć: py server.py
Otwórz http://localhost:8000 w Chrome. Nie otwieraj index.html bez serwera.
Wybierz okazję, naciśnij mikrofon, wpisuj odpowiedzi (lub użyj mikrofonu),
na pytanie o przygotowanie tekstu odpowiedz „tak”, wybierz pakiet i symuluj płatność.
Bez konfiguracji działa szablon demo, nie prawdziwa AI. Nie pobieramy pieniędzy.
Głos zależy od przeglądarki. Generowanie muzyki, MP3 i dodatki nie są podłączone.

2. TEST NA TELEFONIE PRZEZ HTTPS
Wgraj index.html, server.py, osiolek.webp i README.txt do katalogu głównego
prywatnego repozytorium GitHub (rozpakowane pliki, nie ZIP).
Na hostingu Python (np. Render) ustaw start: python server.py, bez dodatkowych
bibliotek; build: echo Ready. Sprawdź aktualne warunki hostingu.
Serwer korzysta ze zmiennej PORT. Otwórz adres HTTPS w Chrome na telefonie.
Zezwól na mikrofon. Jeżeli głos nie działa, wpisz odpowiedź.
Ustaw CEZARITO_TEST_PASSWORD jako silne hasło testowe, aby ograniczyć dostęp
również w trybie demonstracyjnym. Nie publikuj hasła w repozytorium.

3. OPCJONALNY TEST PRAWDZIWEJ AI
Na serwerze ustaw sekrety: OPENAI_API_KEY i CEZARITO_TEST_PASSWORD.
AI uruchamia się tylko gdy obie zmienne istnieją; w innym przypadku działa demo.
Opcjonalnie OPENAI_MODEL (domyślnie gpt-4o-mini).
Klucz API może generować koszty, niezależnie od subskrypcji ChatGPT.
Nie używaj prawdziwych danych klientów w teście. Po zakończeniu wyłącz klucz.
Serwer ogranicza liczbę sesji (200), odpowiedzi (14 na sesję) i prób AI
(60 na godzinę na proces). To nie jest twardy limit kosztów ani ochrona produkcyjna.

4. MONETYZACJA
Pakiety: Standard 19,99 zł; Premium 39,99 zł; Royal VIP 69,99 zł.
Są to ceny przykładowe i planowane świadczenia. Wybór pakietu, identyfikator
zamówienia, stan oczekiwania i potwierdzenie płatności testowej działają na serwerze.
Żaden operator płatności ani generator muzyki nie jest podłączony. Nie zbieramy
numerów kart. Po symulacji odblokowuje się pełny tekst, nie nagranie.
Sesje i zamówienia są w pamięci procesu (wygasają po godzinie bezczynności;
restart usuwa dane). Nie ma trwałej bazy danych, zwrotów, wysyłki ani panelu.
Przed sprzedażą: trwałe zamówienia, prawdziwa bramka z weryfikacją podpisu
webhooków, idempotentna generacja po potwierdzeniu zapłaty, muzyczne API z
licencją, limity kosztów, prywatność/regulamin, zwroty oraz testy bezpieczeństwa.

5. AUTOMATYCZNA KONFIGURACJA RENDER (BLUEPRINT)
Rozpakuj paczkę i wgraj wszystkie pliki, w tym render.yaml, do głównego katalogu
prywatnego repozytorium GitHub. Na https://dashboard.render.com wybierz New > Blueprint,
podłącz repozytorium i sprawdź, czy wybrany plan to Free. Podaj silne, własne hasło
CEZARITO_TEST_PASSWORD (nie udostępniaj go w czacie ani w repozytorium).
Zatwierdź wdrożenie. Otwórz przydzielony przez Render adres HTTPS na telefonie.
Na początku nie dodawaj OPENAI_API_KEY: aplikacja uruchomi się w trybie demo.
Render Free usypia usługę po 15 minutach bez ruchu; restart usuwa sesje i zamówienia.
Nie jest to wersja do sprzedaży. Przed uruchomieniem płatnych usług dodaj klucze
wyłącznie w ustawieniach Environment i sprawdź koszty oraz zabezpieczenia.
Dokumentacja: https://render.com/docs/infrastructure-as-code

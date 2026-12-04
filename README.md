# OSIOŁEK RECORDS

Demo strony, która prowadzi rozmowę po polsku i tworzy tekst piosenki na życzenie. Nie generuje pliku audio.

## Wdrożenie na Renderze

Repozytorium zawiera plik render.yaml dla usługi Python. W Renderze:

1. Wybierz New → Blueprint i połącz repozytorium tamasznow0503-hue/cezarito.pl z gałęzią main.
2. Przed wdrożeniem ustaw OPENAI_API_KEY jako sekret w panelu Rendera. Nie dodawaj klucza do repozytorium ani nie wysyłaj go w czacie. OPENAI_MODEL ma domyślną wartość gpt-4o-mini.
3. Zatwierdź wdrożenie Blueprint. Sprawdź endpoint /health; pole ai_configured powinno mieć wartość true.
4. W ustawieniach usługi Render dodaj domenę cezarito.pl (Render obsłuży też wariant www). Skonfiguruj rekordy DNS wskazane przez Render u operatora domeny, a następnie zweryfikuj domenę w panelu.

GitHub Pages nie uruchomi server.py; strona potrzebuje usługi Python z HTTPS. Nie ma jeszcze skonfigurowanego hostingu ani DNS w tym repozytorium.

## Ważne

- Repozytorium jest publiczne. Nie umieszczaj w nim sekretów ani danych użytkowników.
- Demo nie ma logowania ani ochrony przed nadużyciami. Ustaw limity wydatków dla klucza API i nie udostępniaj szeroko publicznego endpointu bez dodatkowych zabezpieczeń.
- Bez OPENAI_API_KEY strona się otworzy, ale rozmowa AI nie zadziała. Koszty użycia API OpenAI są niezależne od planu Rendera.
- Darmowa usługa Rendera usypia się po okresie bez ruchu; pierwsze otwarcie po uśpieniu może potrwać około minuty.
- Mikrofon wymaga HTTPS i zgody przeglądarki; rozpoznawanie mowy może zależeć od przeglądarki i urządzenia.

# CEZARITO — muzyczne życzenia

Aplikacja rozmawia po polsku i tworzy osobiste teksty piosenek. **OpenAI generuje tekst i opis stylu, a ElevenLabs Music tworzy z niego śpiewany utwór MP3.**

## Konfiguracja Render

Usługa działa jako Python Web Service z pliku `render.yaml`. Ustaw w Environment Rendera:

- `OPENAI_API_KEY` — prawidłowy klucz OpenAI, potrzebny do rozmowy i tekstu.
- `ELEVENLABS_API_KEY` — klucz ElevenLabs, potrzebny do generowania audio.
- `OPENAI_MODEL` — opcjonalnie; domyślnie `gpt-4o-mini`.

Klucze są sekretami serwera: nie dodawaj ich do repozytorium ani do kodu przeglądarki. Po wdrożeniu sprawdź `/health`; pola `ai_configured` i `music_configured` informują, czy klucze są obecne. Sam status nie potwierdza ich ważności.

Render instaluje pakiety z `requirements.txt` podczas budowania. Zmiany w gałęzi `main` wdrażają się przez połączoną usługę Render.

## Generowanie muzyki

Po wygenerowaniu tekstu użytkownik może wybrać **Stwórz utwór z wokalem**. `POST /api/music` przyjmuje JSON z polami `lyrics` i `style`, a zwraca audio `audio/mpeg` do odsłuchu i pobrania jako MP3.

ElevenLabs Music wymaga planu z dostępem do Music API. Generowanie może zużywać płatne kredyty; aplikacja nie wysyła automatycznego żądania audio, użytkownik uruchamia je przyciskiem. Limit wejścia wynosi 6132 znaki, 30 niepustych wierszy i 200 znaków na wiersz; audio jest ograniczone do 20 MB. Serwer dopuszcza jedno generowanie naraz i stosuje 60-sekundową przerwę.

## Bezpieczeństwo

Repozytorium jest publiczne. Nie zapisuj w nim sekretów ani danych użytkowników. Publiczny endpoint nie wymaga logowania; ustaw limity wydatków u dostawców API i monitoruj użycie. Mikrofon wymaga HTTPS i zgody przeglądarki.

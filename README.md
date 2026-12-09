# CEZARITO 2.0 — muzyczne życzenia (wersja testowa)

Aktualny prototyp: rozmowa, fragment tekstu, trzy pakiety, zamówienie i symulowana płatność. Nie pobiera pieniędzy, nie generuje MP3. Wcześniejszy endpoint muzyczny jest nieaktywny w tej wersji.

Serwis Render: https://cezarito-pl.onrender.com — istniejąca usługa, gałąź main. Nie twórz nowego serwisu. Zachowano dotychczasową konfigurację render.yaml i zmienne środowiskowe. Python używa wyłącznie biblioteki standardowej.

Bez ustawionego CEZARITO_TEST_PASSWORD i OPENAI_API_KEY jednocześnie aplikacja działa w trybie demo bez wywołań płatnego AI. Hasło i klucze ustawiaj tylko w Render Environment. Repozytorium jest publiczne; nie zapisuj sekretów ani danych osobowych. Sesje i zamówienia są nietrwałe. Nie jest to wersja produkcyjna.

Szczegóły testów: [README.txt](README.txt). 

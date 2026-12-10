CEZARITO — aktualny stan wersji testowej (10.12.2026)

Pełna dokumentacja techniczna: README.md.
Uruchomienie lokalne: python server.py, następnie http://localhost:8000.
Bez klucza działa szablon demo. Prawdziwe AI wymaga OPENAI_API_KEY i CEZARITO_TEST_PASSWORD.
Model domyślny: gpt-6-luna; OPENAI_MODEL pozwala jawnie wybrać inny model.
Testy: python mp3_selftest.py oraz python music_agent_selftest.py.
Klucze i hasła tylko w ustawieniach środowiska Render, nigdy w kodzie.
Płatności symulowane. Produkcja MP3 wymaga autoryzowanego niezależnego agenta.
Agent ma własny serwis: https://cezarito-music-agent.onrender.com/owner.
Nie udostępniać publicznej sprzedaży przed pełnym testem z prawdziwym MP3.
SQLite na bezpłatnym hostingu nie gwarantuje zachowania danych po wymianie instancji.
Testy MP3 wykorzystują krótki sygnał dźwiękowy, nie gotową piosenkę.

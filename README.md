# CEZARITO 4.0 — test dostawy MP3

Serwis https://cezarito-pl.onrender.com. Płatności pozostają symulowane. Po zamówieniu operator odbiera tekst i styl przez GET /api/operator/orders, a następnie przesyła rzeczywiste bajty MP3 przez POST /api/operator/orders/{order_id}/tracks/{1|2} z Content-Type: audio/mpeg. Oba endpointy wymagają Authorization: Bearer z CEZARITO_OPERATOR_KEY ustawionym wyłącznie na Render. Nie podawaj klucza klientom ani nie zapisuj w repozytorium. Limit 12 MiB na plik. Po otrzymaniu dwóch plików klient odtwarza i pobiera MP3 z własnej sesji. Żadna zewnętrzna usługa muzyczna nie jest wywoływana przez stronę.

Ograniczenia prototypu: dane sesji i nagrania w pamięci, reset przy restarcie, czas sesji 24h od ostatniej aktywności, limit 96 MiB łącznie, dwie wersje w każdym zamówieniu testowym. Przed produkcją potrzebne trwałe prywatne przechowywanie, prawdziwe płatności, pełna walidacja/dekodowanie audio i odzyskiwanie zamówień.

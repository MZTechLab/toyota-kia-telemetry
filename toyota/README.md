# Toyota · MyToyota EU

[Podłącz konto i uruchom panel](../README.md#mytoyota) · [Panel lokalny](http://127.0.0.1:8787/)

![Stan samochodu i wykres poziomu paliwa na danych demonstracyjnych](../docs/toyota.png)

## Wyniki testu na C-HR 1.8 Hybrid z 2022 roku

- Z chmury odczytano przebieg, poziom paliwa, zasięg, ostrzeżenia, ostatni parking, rygle i położenie szyb. Domknięcie drzwi i zaryglowanie to osobne odczyty. Kreska oznacza brak pomiaru.
- W tabeli przejazdów przycisk **Mapa** wyświetla punkty GPS konkretnej podróży. Zielony znacznik oznacza start, pomarańczowy koniec. **Pokaż ostatni parking** wskazuje ostatnią pozycję zgłoszoną przez samochód.
- Przy wybudzeniu Toyota zaakceptowała żądanie i zwróciła nowszy stan. Oddzielne testy obu poleceń zamków zakończyły się kodem `CTP-REMOTE-40014`. Profil nie zgłaszał uprawnień do sterowania zamkami. Panel wyświetla deklarowane możliwości i udostępnia wyłącznie ręczne odświeżenie.

## Jak czytać statystyki

![Przykładowe podsumowanie jazdy hybrydowej na fikcyjnych danych](../docs/toyota-statystyki.png)

Podsumowanie korzysta z ostatnich 100 widocznych przejazdów. Filtry 7 i 30 dni zawężają ten zbiór. Dla każdej podróży z pomiarem spalania obliczamy litry jako dystans w kilometrach razy l/100 km podzielone przez 100. Średnie spalanie ważymy dystansem. Procent EV uwzględnia wyłącznie przejazdy z podanym dystansem elektrycznym. Pod paskiem podajemy liczbę tras z danymi dla obu obliczeń.

## Synchronizacja

- Biblioteka [pytoyoda](https://github.com/pytoyoda/pytoyoda) 7.0.4 pobiera do 50 ostatnich podróży z 90 dni. Panel aktualizuje rekordy według czasu startu. W cyklu pobiera do 15 brakujących śladów. Dla podróży starszych niż doba może zachować pusty wynik bez kolejnych prób.
- Wykres obejmuje do 1008 próbek. `GET /api` zwraca stan i historię, a `GET /route/<czas_startu_unix>` punkty GPS. Wymagane jest uwierzytelnienie.
- Po [włączeniu poleceń](../README.md#prywatność-i-sterowanie) przycisk **Odśwież stan z auta** prosi moduł łączności o aktualizację. Panel sprawdza czas raportu trzykrotnie co 10 sekund. Przyjęcie żądania przez serwer bez nowego czasu nie potwierdza odpowiedzi pojazdu.

W pliku `toyota/.env` możesz ustawić `INTERVAL=600` (minimum 300 sekund) oraz `WAKE_SECONDS=3600`. Godzinny odstęp między ręcznymi próbami wprowadzono w aplikacji, aby ograniczyć wykorzystanie akumulatora 12 V. Zmiany zastosuj poleceniem `docker compose up -d` z katalogu `toyota`.

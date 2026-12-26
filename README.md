**Polski** · [English](README.en.md)

# Telemetria Toyoty i Kia w Dockerze

Dwa niezależne panele WWW po polsku dla europejskich kont **MyToyota** i **Kia Connect**. Każdy pobiera dane z chmury producenta, zapisuje historię w SQLite i pokazuje ją w przeglądarce. Możesz uruchomić jeden panel albo oba. Wystarczy Docker z Compose, bez Home Assistanta i adaptera OBD.

[Uruchomienie](#jak-podłączyć-własne-konto) · [Toyota i wyniki testów](toyota/) · [Kia i wyniki testów](kia/) · [Prywatność](#prywatność-i-sterowanie)

![Toyota — przykładowy przebieg, paliwo, zasięg i stan drzwi](docs/toyota.png)

*Wszystkie zrzuty powstały w przeglądarce na fikcyjnych danych. Nie zawierają rzeczywistych tras, lokalizacji ani identyfikatorów aut.*

## Toyota na mapie

Kliknij **Mapa** przy wybranym przejeździe. Zielony punkt oznacza start, pomarańczowy koniec, a niebieska linia łączy punkty GPS zwrócone przez MyToyota.

![Przykładowa trasa przez Warszawę z zaznaczonym początkiem i końcem](docs/toyota-route.png)

**Pokaż ostatni parking** przybliża ostatnią pozycję zgłoszoną przez samochód. Czas nad mapą mówi, kiedy zarejestrowano pozycję. Auto mogło się od tego czasu przemieścić.

![Przykładowa pozycja zaparkowanej Toyoty przy Stadionie Narodowym](docs/toyota-parking.png)

*Na zrzutach pokazano symulację w Warszawie. Trasę demonstracyjną wyznaczono za pomocą [OSRM](https://project-osrm.org/). Mapa i dane © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).*

## Co udało się odczytać i sprawdzić

| Funkcja | Toyota C-HR 1.8 Hybrid, 2022 | Kia ProCeed, 2020 |
|---|---|---|
| Stan auta | Przebieg, paliwo, zasięg, rygle i szyby | Przebieg, zasięg, akumulator 12 V, rygle i alarmy TPMS |
| Historia | Ślad GPS, dystans EV, zużycie paliwa | Dystans, czas jazdy i postoju, prędkość średnia i maksymalna, CSV |
| Mapa | Ostatni parking i przebieg podróży | Pozycje zebrane przez panel, bez pełnej trasy |
| Sterowanie | Wybudzenie potwierdzone. API odrzuciło polecenia zamków. | Nowszy raport potwierdził zaryglowanie. Odryglowanie pozostaje niepotwierdzone. |

To obserwacje z dwóch konkretnych samochodów, zebrane podczas rozwoju projektu. Dostęp zależy m.in. od regionu, wyposażenia, aktywnych usług i wersji API. Biblioteki są nieoficjalne. Projekt nie jest powiązany z producentami.

![Kia — widok podróży, wykres dziennych dystansów i eksport CSV](docs/kia-podroze.png)

## Jak podłączyć własne konto

1. W aplikacji producenta sprawdź, czy pojazd jest przypisany do Twojego konta i widać aktualne dane. Każdy panel zakłada **jeden samochód na koncie**. Potrzebujesz e-maila i hasła producenta. Kreator nie obsługuje interaktywnego logowania SSO ani dodatkowego wyzwania OTP.
2. Przygotuj Git, Docker z BuildKit oraz Docker Compose v2. Skopiuj adres z **Code → HTTPS** i zastąp nim `ADRES_REPOZYTORIUM` w poleceniu poniżej.

```bash
git clone ADRES_REPOZYTORIUM
cd toyota-kia-telemetry
```

3. Wybierz poniższy zestaw poleceń. Uruchamiaj go w katalogu głównym repozytorium. Kreator pyta najpierw o dane producenta, potem o **nowy login i osobne hasło do panelu WWW**. Hasło panelu musi mieć przynajmniej 12 znaków. Wpisywane hasła są ukryte.

### MyToyota

```bash
docker compose -f toyota/compose.yaml build
docker compose -f toyota/compose.yaml run --rm toyota python setup.py
docker compose -f toyota/compose.yaml up -d
```

Otwórz [panel Toyoty](http://127.0.0.1:8787/) i zaloguj się danymi WWW wybranymi w kreatorze.

### Kia Connect

```bash
docker compose -f kia/compose.yaml build
docker compose -f kia/compose.yaml run --rm kia python setup.py
docker compose -f kia/compose.yaml up -d
```

Otwórz [panel Kia](http://127.0.0.1:8788/). PIN Kia nie jest potrzebny do konfiguracji odczytu. Import starszych przejazdów odbywa się partiami.

### Codzienne korzystanie

Serwer działa nawet po zamknięciu przeglądarki. Po zakończeniu cyklu czeka domyślnie 600 sekund. Strona pobiera widok co 30 sekund. Czas raportu samochodu może być starszy od czasu pobrania. Jeśli pojazd jest poza zasięgiem, odświeżanie strony nie zapewni nowego raportu.

- **Zmiana hasła** — zatrzymaj wybraną usługę przez `docker compose -f toyota/compose.yaml stop`, ponów krok z `setup.py`, potem uruchom usługę przez `up -d`. Dla Kia użyj pliku z katalogu `kia`.
- **Błąd logowania** — HTTP 401 dotyczy loginu WWW. Komunikat o błędzie pobierania w panelu dotyczy połączenia z chmurą lub danych producenta. Sprawdź `docker compose -f toyota/compose.yaml logs --tail 30` albo analogiczne polecenie dla Kia. Zanonimizuj logi przed publikacją.
- **Aktualizacja** — wykonaj `git pull --ff-only`, a następnie `docker compose -f kia/compose.yaml up -d --build` lub odpowiednik dla Toyoty.

## Prywatność i sterowanie

Domyślnie oba panele działają **tylko do odczytu** i nasłuchują na interfejsie lokalnym. Przy dostępie zdalnym użyj tunelu SSH albo HTTPS z kontrolą dostępu. HTTP Basic Auth samo nie szyfruje transmisji.

Aby świadomie włączyć polecenia, w katalogu wybranej marki utwórz plik `.env` z wierszem `ALLOW_COMMANDS=1`. Z tego katalogu wykonaj `docker compose up -d`. Powrót do `ALLOW_COMMANDS=0` i ponowne `up -d` blokuje polecenia. Każdy zalogowany użytkownik danego panelu uzyskuje wtedy dostęp do sterowania. Polecenia mogą fizycznie zmienić stan auta. Szczegóły i ograniczenia znajdziesz w dokumentacji marki.

- Wolumeny `telemetry-toyota_telemetry` i `telemetry-kia_telemetry` są oddzielne. Plik `/data/settings.json` zawiera **jawne hasło producenta** i skrót hasła WWW. Administrator Dockera ma do niego dostęp. Baza `/data/telemetry.db` zawiera prywatne pomiary i lokalizacje. Nie udostępniaj wolumenów, kopii, eksportów ani odpowiedzi API.
- Nie ma automatycznego kasowania historii. Polecenie `docker compose down -v` usuwa wolumen projektu. Zmiana pojazdu wymaga oddzielnej bazy, aby nie połączyć historii.
- Po otwarciu mapy przeglądarka pobiera kafle z [OpenStreetMap](https://www.openstreetmap.org/copyright). Dostawca widzi żądany obszar. W repozytorium znajduje się [Leaflet z licencją](static/LICENSE).

## Kod

W katalogu każdej marki znajdziesz `app.py` (Flask, Waitress, SQLite), `index.html`, Dockerfile i konfigurację Compose. Wspólne są kreator `setup.py` i lokalne pliki Leaflet. Integracje wykorzystują [pytoyoda](https://github.com/pytoyoda/pytoyoda) oraz [hyundai_kia_connect_api](https://github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api).

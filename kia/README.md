**Polski** · [English](README.en.md)

# Kia · Kia Connect EU

[Podłącz konto i uruchom panel](../README.md#kia-connect) · [Panel lokalny](http://127.0.0.1:8788/)

![Kia — przykładowy stan auta na fikcyjnych danych](../docs/kia.png)

## Wyniki testu na ProCeed z 2020 roku

**Samochód** pokazuje przebieg, zasięg, akumulator 12 V, pracę silnika, drzwi i rygle, maskę, bagażnik, klimatyzację i ostrzeżenia. W testowanym aucie Kia udostępniła ostrzeżenie o rezerwie i alarmy niskiego ciśnienia. Brakowało poziomu paliwa w procentach i ciśnienia w barach.

**Mapa** pokazuje zapisane pozycje od uruchomienia panelu. Kolejne próbki z tą samą lokalizacją są łączone. Czerwony punkt wskazuje najnowszą pozycję. Historia przejazdów z API nie zawierała pełnego śladu GPS.

**Dane API** pozwalają filtrować odczyty po nazwie. Przykładowe hasła wyszukiwania to `battery`, `door`, `fuel` i `tire`. Widok może zawierać dane prywatne.

## Podróże i eksport

![Kia — fikcyjne przejazdy i podsumowanie miesiąca](../docs/kia-podroze.png)

Wybierz miesiąc, aby zobaczyć dystans dzienny, czas jazdy i postoju oraz prędkości. **Pobierz CSV** eksportuje wczytane szczegóły miesiąca. Podsumowanie może pojawić się wcześniej niż pełna tabela. Aplikacja pobiera do 12 dni szczegółów w cyklu, sięgając do 12 miesięcy wstecz w zależności od dostępności danych. Wykres i mapa obejmują do 1008 pomiarów.

Korzystamy z [konkretnej rewizji biblioteki](https://github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api/tree/8425312e9acc630cc0b4c35d75bf66de7bd4e887). Europejski interfejs oznaczony jako region 9 dostarcza bieżący stan i większość poleceń. Region 1 obsługuje historię podróży i cel nawigacji. Kod porównuje VIN pojazdu między interfejsami. Awaria historii może wystąpić przy działającym odczycie stanu.

## Opcjonalne sterowanie

Najpierw przeczytaj [zasady włączania poleceń](../README.md#prywatność-i-sterowanie). Zielona ramka w panelu wskazuje deklarację obsługi, znak zapytania oznacza brak potwierdzenia. Przed wysłaniem polecenia upewnij się, że można je bezpiecznie wykonać. Szczególnie przy poruszaniu szybami sprawdź otoczenie auta.

| Polecenie | Wynik lub ograniczenie |
|---|---|
| Wybudź auto | Ręczne żądanie nowego raportu. Formularz nie wymaga PIN-u dla tej operacji. |
| Zarygluj drzwi | W teście świeży raport po poleceniu potwierdził zaryglowanie czterech drzwi. |
| Odrygluj drzwi | Brak świeżego odczytu potwierdzającego wykonanie w teście. |
| Przednie lub wszystkie szyby | Dostępne opcje otwarcia, uchylenia i zamknięcia. Profil zgłosił obsługę, ale brakowało odczytu położenia wszystkich czterech szyb. Nie potwierdzono wykonania poleceń. |
| Valet, wyłączenie świateł | Zgłoszone przez profil, bez testu fizycznego. Valet służy do przekazania auta innej osobie, np. obsłudze parkingu. |
| Cel nawigacji | Wprowadź szerokość i długość oddzielone przecinkiem, z kropką dziesiętną. Odbiór przez nawigację niepotwierdzony. |
| Światła awaryjne, klakson ze światłami | Testowany pojazd nie zgłosił obsługi. |

Poza wybudzeniem formularz żąda PIN-u Kia. Kod sprawdza format 4–8 cyfr i przekazuje PIN do biblioteki na czas operacji. Sam panel nie zapisuje go w bazie. Jeśli nie znasz PIN-u, sprawdź ustawienia profilu w Kia App. Odstęp 20 sekund między próbami jest ograniczeniem panelu.

Dla zamków panel porównuje znacznik czasu oraz cztery rygle przez około 30 sekund. Nie obejmuje to bagażnika. Jeśli nie ma potwierdzenia, sprawdź aktualny stan w aplikacji producenta lub przy aucie przed ponowną próbą. Dziennik wyświetla ostatnie 20 wpisów.

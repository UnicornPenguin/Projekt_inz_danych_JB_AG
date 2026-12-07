# KSE Weather & Electricity Price Intelligence

Projekt realizowany w ramach przedmiotu *Inżynieria Danych*. Obejmuje budowę potoku danych oraz aplikacji internetowej służącej jako dashboard.

Zakres obejmuje analizę zależności pomiędzy wybranymi warunkami meteorologicznymi a poziomem i zmiennością rynkowych cen energii elektrycznej (RCE), w oparciu o dane **PSE** oraz **Open-Meteo**.

## 1. Kontekst, problem i odbiorca

Celem projektu jest uporządkowanie wiedzy o tym, jak ceny RCE współwystępują z temperaturą, prędkością wiatru, usłonecznieniem oraz porą doby. Aplikacja wspiera analizę historyczną i wskazywanie okresów potencjalnie podwyższonego ryzyka cenowego; nie jest systemem automatycznego handlu ani narzędziem prognozowania cen.

Odbiorcą jest analityk rynku energii, specjalista ds. zakupów energii lub osoba analizująca ryzyko cenowe, która potrzebuje spójnego zestawienia danych zamiast ręcznego łączenia różnych źródeł.

**Główny problem informacyjny:** dane meteorologiczne i energetyczne mają różną częstotliwość oraz strukturę, a bez ich połączenia trudno ocenić ich współzmienność w jednym ujęciu czasowym.

| Miernik użyteczności | Opis |
| :--- | :--- |
| Czas przygotowania analizy | Czas potrzebny na zestawienie danych pogodowych i cenowych przed analizą. |
| Udział dopasowanych rekordów | Odsetek obserwacji poprawnie zsynchronizowanych w czasie. |
| Automatyzacja analiz | Liczba ujęć dostępnych bez ręcznego przetwarzania. |
| Kompletność i aktualność | Pełność szeregów czasowych oraz świeżość danych w warstwie wynikowej. |

### Pytania badawcze

Wszystkie pytania są opisowe - korelacja nie jest dowodem przyczynowości. W P3 analizuje się obecność lub brak usłonecznienia, a nie bezpośrednio produkcję fotowoltaiczną.

| Nr | Pytanie badawcze | Metoda i oczekiwany wynik |
| :--- | :--- | :--- |
| **P1** | W jakim stopniu temperatura powietrza jest powiązana ze zmianami cen RCE? | Korelacja Pearsona; średnia, mediana i liczba godzin w przedziałach temperatur: poniżej 0°C, 0–15°C, 15–25°C, powyżej 25°C; wykres rozrzutu. |
| **P2** | Jaka jest zależność między prędkością wiatru a poziomem i zmiennością cen RCE? | Korelacja Pearsona; średnia i odchylenie standardowe cen w kategoriach prędkości wiatru; wykres rozrzutu. |
| **P3** | Czy poziom usłonecznienia jest związany z występowaniem okresów obniżonych cen RCE? | Porównanie średniej i mediany cen dla godzin z `sunshine = 0` oraz `sunshine > 0` w przyjętym oknie dziennym; korelacja pomocnicza. |
| **P4** | Jak zmieniają się poziom i zmienność cen RCE w zależności od godziny doby? | Profil dobowy UTC (średnia, mediana, odchylenie standardowe, liczebność) oraz przebieg cen w ostatnich 168 godzinach danych. |

## 2. Zmienne i źródła

### Zmienne i pola analityczne

| Pole / zmienna | Znaczenie | Źródło lub przekształcenie |
| :--- | :--- | :--- |
| `dtime_utc` | Znacznik czasu przedziału ceny | PSE; preferowany czas w module analitycznym. |
| `date` | Znacznik czasu pogody | Open-Meteo; możliwy czas alternatywny. |
| `price_pln` | Cena RCE (PLN/MWh) | PSE. |
| `temperature` | Temperatura powietrza (°C) | Open-Meteo. |
| `windspeed` | Prędkość wiatru (km/h - do potwierdzenia) | Open-Meteo. |
| `sunshine` | Usłonecznienie (jednostka do potwierdzenia) | Open-Meteo. |
| `hour` | Czas UTC zaokrąglony w dół do godziny | `floor('h')` z `dtime_utc`. |
| `price` (godzinowa) | Średnia cena w godzinie (PLN/MWh) | `mean(price_pln)` po `hour`. |
| `temperature` / `windspeed` / `sunshine` (godz.) | Wartość pogodowa przypisana do godziny | Pierwsza dostępna wartość w danej godzinie. |
| `hour_of_day` | Godzina doby `00–23` UTC | Godzina z timestampu. |

Pozostałe pola obecne w CSV (m.in. `rain`, `snowfall`, `apparent_temperature`, `pse_time`, `period`, `period_utc`, `business_date`, `publication_ts_utc`) pozostają metadanymi lub danymi pomocniczymi bez dodatkowych funkcji w obecnym dashboardzie.

### Źródła

1. **PSE** - dane cenowe RCE (`price_pln`, `dtime_utc`, metadane okresów); wymaga potwierdzenia dokumentacji endpointu i semantyki przedziału czasu.
2. **Open-Meteo** - dane pogodowe (`temperature`, `windspeed`, `sunshine` oraz pomocniczo `rain`, `snowfall`, `apparent_temperature`); wymaga potwierdzenia lokalizacji, jednostek, strefy czasowej i parametrów API.
3. **Plik serving CSV** - `data_pipeline/serving/weather_pse_merged.csv` (wskazane ok. 81 021 wierszy do ponownej weryfikacji po uruchomieniu potoku).

## 3. Architektura i przepływ danych

Schemat logiczny obejmuje architekturę docelową z rozróżnieniem etapów wymagających weryfikacji:

* **PSE API (RCE) + Open-Meteo API (pogoda)** → automatyczne pobranie i zapis danych RAW
* czyszczenie / normalizacja jednostek i znaczników czasu **[DO WERYFIKACJI]**
* scalenie po dopasowanym znaczniku czasu → `weather_pse_merged.csv`
* Django: `views.py` → `dashboard_analytics.py` (agregacja godzinowa i statystyki)
* Django: `templates/index.html` (KPI, wykresy, tabele i przycisk pipeline)

| Etap przepływu | Opis działania | Status / uwaga |
| :--- | :--- | :--- |
| **Pobranie RAW** | Automatyczne pobranie z PSE API (RCE) oraz Open-Meteo API (pogoda) i zapis danych RAW. | W `views.py` akcja `run_full_pipeline` wywołuje `fetch_and_save_raw_weather()`, a następnie `run_merge_and_serving()`; brak bezpośredniego wywołania pobierania PSE. |
| **Czyszczenie / normalizacja** | Czyszczenie i normalizacja jednostek oraz znaczników czasu. | **Do weryfikacji** - w udostępnionym `views.py` nie ma osobnego kroku czyszczenia. |
| **Scalenie (serving)** | Scalenie po dopasowanym znaczniku czasu do `weather_pse_merged.csv`. | Wywoływane przez `run_merge_and_serving()`. |
| **Analiza w Django** | `views.py` → `dashboard_analytics.py` (agregacja godzinowa i statystyki). | Jednostką analizy jest godzina UTC; ceny 15-minutowe są uśredniane na godzinę, a pogoda pobierana jako jeden niepusty odczyt tej godziny (warto sprawdzić, czy dane pogodowe są powielane przy scalaniu). |
| **Prezentacja w interfejsie** | `templates/index.html` (KPI, wykresy, tabele i przycisk pipeline). | Formularz przycisku został celowo zachowany bez zmian; opis jego pełnego działania należy dopasować do faktycznej implementacji. |

Jeśli zapytanie do Open-Meteo dotyczy jednego punktu, wyników nie należy uogólniać jako „pogody w Polsce” zestawionej z ceną krajową - sformułowanie powinno odnosić się do danych meteorologicznych dla wybranej lokalizacji.

## 4. Transformacje i logika analiz

| Obszar | Logika obliczeń i wizualizacji | Uwagi interpretacyjne |
| :--- | :--- | :--- |
| **Temperatura a RCE** | Współczynnik Pearsona, liczba par oraz statystyki RCE w przedziałach temperatur (`<0`, `0-15`, `15-25`, `>25°C`) i wykres rozrzutu. | Uwzględniać sezonowość, porę dnia i nierówną liczebność grup. |
| **Wiatr a RCE** | Korelacja Pearsona oraz rozkład cen w kategoriach `<10`, `10-25` i `≥25 km/h` (średnia, odchylenie standardowe) i wykres rozrzutu. | Odchylenie standardowe opisuje zróżnicowanie w grupie, nie dowodzi wpływu wiatru. |
| **Usłonecznienie a RCE** | Porównanie średniej i mediany cen dla `sunshine = 0` i `sunshine > 0` w godzinach `07:00-17:59` UTC + korelacja pomocnicza. | Wskaźnik uproszczony; warto potwierdzić jednostki i dopasować okno do pory roku oraz strefy czasu. |
| **Profil dobowy RCE** | Dla każdej godziny UTC: średnia, mediana, odchylenie standardowe i liczebność; dodatkowo przebieg cen w ostatnich 168 godzinach CSV. | Ostatnie 168 godzin to koniec zakresu historycznego, niekoniecznie bieżące 7 dni kalendarzowych. |

## 5. Kontrola jakości danych

Planowane jest co najmniej pięć automatycznych testów obejmujących minimum trzy rodzaje reguł (kryteria do wdrożenia, niepotwierdzone jako wykonane):

| Test | Rodzaj reguły | Warunek |
| :--- | :--- | :--- |
| **DQ-01** | Kompletność | Brak pustych `dtime_utc` i `price_pln` w rekordach przeznaczonych do serving. |
| **DQ-02** | Unikalność / integralność | Brak duplikatów znacznika czasu + identyfikatora przedziału ceny po ustaleniu właściwego klucza. |
| **DQ-03** | Zakres | `temperature` w uzasadnionym przedziale (np. `-50..60°C`); jawne alerty zamiast cichego usuwania. |
| **DQ-04** | Dziedzinowy | `windspeed ≥ 0` oraz `sunshine ≥ 0`, z kontrolą deklarowanej jednostki. |
| **DQ-05** | Spójność czasu | Poprawne parsowanie UTC oraz oczekiwana liczba próbek ceny na godzinę lub jawnie zgłoszone braki. |
| **DQ-06** *(opcjonalny)* | Aktualność | Maksymalny wiek ostatniego rekordu i raport przerw w szeregu czasowym. |

Niepowodzenie testu musi być widoczne (kod zakończenia różny od zera, czytelny raport w terminalu i/lub plik raportu JSON). Oznaczenie „5/5 passed” może pojawić się dopiero po rzeczywistym uruchomieniu testów.

## 6. Cztery perspektywy projektu

| Perspektywa | Opis |
| :--- | :--- |
| **Biznesowa** | Wspiera analityków i kupców energii w wyznaczaniu okien cenowych, ocenie zmienności cen w różnych warunkach pogodowych i wyborze okresów do dalszej analizy; zmniejsza ręczne przygotowanie danych. Koszty w wariancie dydaktycznym obejmują komputer/serwer, sieć, utrzymanie kodu i kontrolę jakości (bez podawania kwoty bez pomiarów). |
| **Dziedzinowa** | Ceny RCE odzwierciedlają warunki rynkowe - nie wyjaśnia ich sama pogoda (istotne są też popyt, produkcja OZE, ograniczenia systemu i sezonowość). Dane pogodowe dotyczą wybranej lokalizacji, a cena innego zasięgu przestrzennego. |
| **Techniczna** | Python i `pandas` (pobieranie/przetwarzanie), CSV w warstwie serving, Django (aplikacja) i Chart.js (wykresy); rozdzielenie RAW/CLEAN/SERVING. Przy 100× większych danych wskazane są Parquet i partycjonowanie, pobieranie przyrostowe, indeksy, przetwarzanie poza żądaniem HTTP, monitoring i harmonogram. |
| **Prawna i etyczna** | Należy sprawdzić warunki korzystania i oznaczania źródeł PSE oraz Open-Meteo, limity API i zasady dalszego udostępniania. W pokazanych kolumnach nie ma oczywistych danych osobowych. Autorzy odpowiadają za definicje, testy i interpretację (m.in. unikanie mylenia korelacji z przyczynowością i błędu lokalizacji). |

## 7. Instalacja i konfiguracja

- Repozytorium powinno mieć jeden główny `requirements.txt` (m.in. Django, `python-dotenv`, `pandas` oraz zależności pobierania API).
- Katalog `venv/` oraz prawdziwy plik `.env` nie powinny być śledzone w Git; należy przygotować `.env.example` i instrukcję tworzenia sekretu.
- W katalogu `django` tworzy się `venv`, instaluje zależności z `../requirements.txt`, generuje lokalny `SECRET_KEY` (przechowywany w `.env` i odczytywany w `settings.py` z `BASE_DIR / ".env"`) oraz wykonuje `migrate` i `runserver`.

## 8. Rejestr decyzji projektowych

| Decyzja | Rozważana alternatywa | Uzasadnienie / ograniczenie |
| :--- | :--- | :--- |
| Dwa źródła: PSE + Open-Meteo | Dodanie TGE / danych generacji | Wystarczające do pytań opisujących cenę i pogodę; ograniczenie złożoności. |
| Pytania o ceny RCE zamiast PV i zapotrzebowania | Rozbudowa o kolejne endpointy | Bieżący serving CSV nie zawiera PV, popytu ani chłodzenia elektrowni. |
| Agregacja cen do godzin | Powielenie obserwacji pogodowych 4× | Porównywalna granulacja; utrata zmienności wewnątrz godziny. |
| Django + Chart.js | Streamlit / Dash | Zachowanie istniejącej aplikacji i jej przycisku pipeline. |
| CSV serving | SQLite / Parquet | Prostota i przenośność w małym projekcie; ograniczenia skali. |
| UTC jako referencja | Czas lokalny | Jednoznaczność łączenia; przy interpretacji dla Polski uwzględnić CET/CEST. |

## 9. Ograniczenia i kierunki rozwoju

### Ograniczenia
- Brak dowodu zależności przyczynowo-skutkowej między meteorologią a ceną.
- Nieustalona lokalizacja i reprezentatywność pogody (należy potwierdzić współrzędne Open-Meteo).
- Brak pomiaru poprawności mapowania czasu oraz brak potwierdzonej semantyki `sunshine` w przekazanych materiałach.
- `price_pln` w dashboardzie jest wartością historyczną, a ostatni rekord nie musi reprezentować ceny bieżącej.
- Brak kontroli zapotrzebowania, produkcji OZE, cen paliw, dni wolnych ani sezonowości.

### Kierunki rozwoju
- Wiele lokalizacji i średnia ważona pogody.
- Model regresji z efektami godziny/tygodnia.
- Raport jakości, harmonogram i analiza przyrostowa.
- Parquet lub SQLite zamiast CSV przy większej skali.
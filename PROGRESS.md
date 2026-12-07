# Progress

## Tydzień 1 - 05-11.10.2026

### Problem, odbiorcy i wybór tematu
Zdefiniowaliśmy odbiorców: analityk rynku energii, specjalista ds. zakupów energii oraz osoby analizujące ryzyko cenowe. Celem jest analiza historyczna współwystępowania rynkowych cen energii elektrycznej (RCE) z temperaturą, prędkością wiatru, usłonecznieniem oraz porą doby (bez automatycznego handlu i prognozowania cen).

### Zmienne i źródła danych
Jako główny obszar analizy przyjęliśmy ceny RCE z PSE (`price_pln`, `dtime_utc`, metadane okresów) zestawiane z danymi pogodowymi z Open-Meteo (`temperature`, `windspeed`, `sunshine` oraz pomocniczo `rain`, `snowfall`, `apparent_temperature`).

Podstawowe pola i agregacje godzinowe w ujęciu UTC:
- `dtime_utc` - znacznik czasu przedziału ceny (PSE),
- `date` - znacznik czasu pogody (Open-Meteo),
- `price_pln` - cena RCE (PLN/MWh),
- `temperature` - temperatura powietrza (°C),
- `windspeed` - prędkość wiatru (km/h - do potwierdzenia),
- `sunshine` - usłonecznienie (jednostka do potwierdzenia),
- `hour` - zaokrąglony w dół czas UTC (`floor('h')` z `dtime_utc`),
- `price` (godzinowa) - średnia cena w godzinie (`mean(price_pln)` po `hour`),
- `temperature` / `windspeed` / `sunshine` (godz.) - pierwsza dostępna wartość w danej godzinie,
- `hour_of_day` - godzina doby `00–23` UTC.

Pozostałe kolumny CSV pozostają metadanymi lub danymi pomocniczymi bez dodatkowych funkcji w aktualnym dashboardzie.

Źródła:
- PSE (dane cenowe RCE)
- Open-Meteo (dane pogodowe)
- Plik serving CSV: `data_pipeline/serving/weather_pse_merged.csv` (ok. 81 021 wierszy do ponownej weryfikacji)

---

## Tydzień 2 - 14-20.10.2026

### Dokumentacja i pytania badawcze
Uporządkowaliśmy cel projektu, mierniki użyteczności oraz cztery opisowe pytania badawcze (P1–P4):
- **P1:** zależność temperatury powietrza od zmian cen RCE (korelacja Pearsona; średnia, mediana i liczba godzin w przedziałach `<0`, `0–15`, `15–25`, `>25°C`; wykres rozrzutu).
- **P2:** zależność prędkości wiatru od poziomu i zmienności cen RCE (korelacja Pearsona; średnia i odchylenie standardowe w kategoriach `<10`, `10–25`, `≥25 km/h`; wykres rozrzutu).
- **P3:** związek usłonecznienia z okresami obniżonych cen RCE (porównanie średniej i mediany dla `sunshine = 0` oraz `sunshine > 0` w godzinach `07:00–17:59` UTC; korelacja pomocnicza).
- **P4:** profil dobowy RCE (średnia, mediana, odchylenie standardowe, liczebność dla każdej godziny UTC oraz przebieg cen w ostatnich 168 godzinach zbioru).

### Pozyskiwanie danych i potok
W `views.py` akcja `run_full_pipeline` wywołuje `fetch_and_save_raw_weather()`, a następnie `run_merge_and_serving()`. Bezpośrednie wywołanie pobierania PSE oraz osobny krok czyszczenia i normalizacji wymagają weryfikacji w potoku.

### Konfiguracja środowiska
Przygotowaliśmy konfigurację opartą o główny plik `requirements.txt` (m.in. Django, `python-dotenv`, `pandas`, zależności API), lokalny `.env` odczytywany w `settings.py` z `BASE_DIR / ".env"`, szablon `.env.example` oraz wykluczenie `venv/` i `.env` z Git.

---

## Tydzień 3 - 21-27.10.2026

### Rozdzielenie warstw i przetwarzanie danych
Uporządkowaliśmy podział przepływu na warstwy raw, clean i serving z docelowym plikiem `data_pipeline/serving/weather_pse_merged.csv`, wskazując etap czyszczenia i normalizacji jako obszar do dalszej weryfikacji.

### Założenia czasowe i przestrzenne analizy
Dopracowaliśmy założenia analityczne wokół godziny UTC: uśrednianie notowań 15-minutowych do godziny oraz przypisywanie jednego niepustego odczytu pogodowego na godzinę (wraz z koniecznością sprawdzenia, czy przy łączeniu nie dochodzi do powielania wartości pogodowych). Uwzględniliśmy również, że odczyt z jednego punktu w Open-Meteo opisuje wybraną lokalizację, a nie cały kraj.

---

## Tydzień 4 - 28.10-03.11.2026

### Rozwój dashboardu i uruchomienie aplikacji
Zintegrowaliśmy warstwy aplikacji w `views.py`, `dashboard_analytics.py` oraz `templates/index.html`, utrzymując istniejący przycisk uruchamiania potoku i porządkując opis jego działania względem faktycznego kodu.

Zweryfikowaliśmy uruchomienie środowiska lokalnie na Pythonie 3.11 i Django 5.2 (utworzenie `venv`, instalacja pakietów z `../requirements.txt`, lokalny `SECRET_KEY`, `migrate`, `check`, `runserver`), wyznaczając kolejne kroki: sprawdzenie czystego klona repozytorium oraz oznaczenie etapu tagiem `tydzien-4`.

### Dokumentacja decyzji i ograniczeń
Zebraliśmy decyzje projektowe (dwa źródła PSE i Open-Meteo, koncentracja na RCE, agregacja godzinowa, Django, CSV w serving, czas UTC) oraz zestawiliśmy ograniczenia obecnego rozwiązania (brak dowodu przyczynowości, niepotwierdzone współrzędne i jednostka `sunshine`, historyczny charakter `price_pln`, brak kontroli czynników rynkowych i pogodowych poza wybranym zakresem) wraz z kierunkami rozbudowy (wiele lokalizacji i średnia ważona, regresja z efektami godziny/tygodnia, raport jakości, harmonogram, analiza przyrostowa, Parquet lub SQLite).
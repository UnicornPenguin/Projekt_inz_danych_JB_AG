
from pathlib import Path
import pandas as pd
import time

print(f'check {__name__}')

DATA_PIPELINE_DIR = Path(__file__).resolve().parent.parent

raw_dir = DATA_PIPELINE_DIR / "raw"
clean_dir = DATA_PIPELINE_DIR / "clean"


def clean_data(weather, pse):
    """Czyszczenie danych pogodowych oraz danych PSE."""

    weather = weather.copy()
    pse = pse.copy()

    # Sprawdzenie wymaganych kolumn
    if "date" not in weather.columns:
        raise ValueError("Brak kolumny date w weather.")

    if "dtime" not in pse.columns:
        raise ValueError(
            f"Brak kolumny dtime w PSE. "
            f"Dostępne: {pse.columns.tolist()}"
        )

    if "rce_pln" not in pse.columns:
        raise ValueError("Brak kolumny rce_pln w PSE.")

    #  Konwersja dat
    weather["date"] = pd.to_datetime(
        weather["date"],
        utc=True,
        errors="coerce",
        format="mixed"
    )

    if "dtime_utc" in pse.columns:
        pse["date"] = pd.to_datetime(
            pse["dtime_utc"],
            utc=True,
            errors="coerce",
            format="mixed"
        )
    else:
        raise ValueError("Brak kolumny dtime_utc w PSE.")

    # Usuwanie nieprawidłowych dat
    weather = weather.dropna(subset=["date"])
    pse = pse.dropna(subset=["date"])

    # Konwersja danych pogodowych na wartości numeryczne
    weather_columns = weather.columns.drop(["date"])

    for column in weather_columns:
        weather[column] = pd.to_numeric(
            weather[column],
            errors="coerce"
        )

    pse["rce_pln"] = pd.to_numeric(
        pse["rce_pln"],
        errors="coerce"
    )

    # Usuwanie nieprawidłowych cen
    pse = pse.dropna(subset=["rce_pln"])

    # Usuwanie duplikatów i sortowanie
    weather = (
        weather.drop_duplicates(subset=["date"])
        .sort_values(by="date")
        .reset_index(drop=True)
    )

    pse = (
        pse.drop_duplicates(subset=["date"])
        .sort_values(by="date")
        .reset_index(drop=True)
    )

    return weather, pse


def run_cleaning():
    """Wczytanie RAW, czyszczenie i zapis plików CLEAN."""

    start = time.perf_counter()

    print("[CLEAN] Rozpoczęcie czyszczenia danych...", flush=True)

   
    clean_dir.mkdir(parents=True, exist_ok=True)

    #Wczytanie danych RAW
    weather = pd.read_json(
        raw_dir / "weather_raw.json"
    )

    pse = pd.read_json(
        raw_dir / "pse_raw.json"
    )

    print(
        f"[CLEAN] Dane pogodowe przed czyszczeniem: "
        f"{len(weather)}",
        flush=True
    )

    print(
        f"[CLEAN] Dane PSE przed czyszczeniem: "
        f"{len(pse)}",
        flush=True
    )

    # Wywołanie funkcji czyszczącej
    weather, pse = clean_data(weather, pse)

    if weather.empty or pse.empty:
        raise ValueError(
            "Po czyszczeniu jeden ze zbiorów danych jest pusty."
        )

    # Zapis oczyszczonych danych
    weather.to_csv(
        clean_dir / "weather_clean.csv",
        index=False
    )

    pse.to_csv(
        clean_dir / "pse_clean.csv",
        index=False
    )

    print(
        f"[CLEAN] Oczyszczone dane pogodowe: {len(weather)}",
        flush=True
    )

    print(
        f"[CLEAN] Oczyszczone dane PSE: {len(pse)}",
        flush=True
    )

    print(
        f"[CLEAN] Zapisano dane do folderu: {clean_dir}",
        flush=True
    )

    print(
        f"[CLEAN] Czas czyszczenia: "
        f"{time.perf_counter() - start:.2f} s",
        flush=True
    )

    return weather, pse


if __name__ == "__main__":
    weather, pse = run_cleaning()

    print("\n_WEATHER_")
    print(weather.head())

    print("\n_PSE_")
    print(pse.head())

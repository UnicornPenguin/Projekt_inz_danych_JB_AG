
from pathlib import Path
from urllib.parse import quote, urljoin
import time

import pandas as pd
import requests_cache
from retry_requests import retry

print(f'check {__name__}')

def fetch_and_save_raw_pse(
    start_date: str = "2024-06-14",
    end_date: str = "2026-10-05",
):
    """Pobieranie danych PSE i zapis do folderu raw."""

    start = time.perf_counter()

    DATA_PIPELINE_DIR = Path(__file__).resolve().parent.parent

    #Konfiguracja sesji
    cache_session = requests_cache.CachedSession(
        str(DATA_PIPELINE_DIR / ".cache_pse"),
        expire_after=-1
    )

    retry_session = retry(
        cache_session,
        retries=2,
        backoff_factor=0.2
    )

    #  API PSE
    endpoint = "rce-pln"

    filter_text = (
        f"business_date ge '{start_date}' "
        f"and business_date le '{end_date}'"
    )

    encoded_filter = quote(filter_text, safe="'")

    url = (
        f"https://api.raporty.pse.pl/api/{endpoint}"
        f"?$filter={encoded_filter}&$first=10000"
    )

    print(
        f"[EXTRACT] Pobieranie danych PSE "
        f"od {start_date} do {end_date}...",
        flush=True
    )

    all_records = []
    page = 1

    #Pobieranie kolejnych stron danych
    while url:

        response = retry_session.get(
            url,
            timeout=(10, 30)
        )

        response.raise_for_status()

        payload = response.json()
        records = payload.get("value", [])

        all_records.extend(records)

        print(
            f"[PSE] Strona {page}: "
            f"pobrano {len(records)} rekordów. "
            f"Łącznie: {len(all_records)}",
            flush=True
        )

        next_link = (
            payload.get("nextLink")
            or payload.get("@odata.nextLink")
        )

        if next_link:
            url = urljoin(response.url, next_link)
        else:
            break

        page += 1

    # Tworzenie DataFrame
    df = pd.DataFrame(all_records)

    if df.empty:
        raise ValueError("API PSE nie zwróciło danych.")

    print(
        f"[EXTRACT] Pobrano {len(df)} rekordów PSE.",
        flush=True
    )

    # Tworzenie folderu RAW
    raw_dir = DATA_PIPELINE_DIR / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    raw_filepath = raw_dir / "pse_raw.json"

    # Zapis danych do JSON
    df.to_json(
        raw_filepath,
        orient="records",
        date_format="iso",
        indent=2
    )

    print(
    f"[PSE] Strona {page}: "
    f"pobrano {len(records)} rekordów. "
    f"Łącznie: {len(all_records)}. "
    f"Cache: {getattr(response, 'from_cache', False)}. "
    f"Czas: {time.perf_counter() - start:.2f} s",
    flush=True
)

    return raw_filepath, df


if __name__ == "__main__":
    sciezka, df = fetch_and_save_raw_pse()

    print("\n--- Pierwsze 5 wierszy ---")
    print(df.head())

    print("\n--- Ostatnie 5 wierszy ---")
    print(df.tail())

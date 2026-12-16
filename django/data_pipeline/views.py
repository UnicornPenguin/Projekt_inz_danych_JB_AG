
from pathlib import Path
import logging
import time
import pandas as pd

from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods

from .funkcje.openmeteo import fetch_and_save_raw_weather
from .funkcje.pse import fetch_and_save_raw_pse
from .funkcje.clean_data import run_cleaning
from .funkcje.models_merge import run_merge_and_serving

from .dashboard_analytics import build_dashboard


logger = logging.getLogger(__name__)

SERVING_PATH = (
    Path(__file__).resolve().parent
    / "serving"
    / "weather_pse_merged.csv"
)


@require_http_methods(["GET", "POST"])
def index(request):

    # Obsługa POST - uruchamianie potoku danych
    if request.method == "POST":

        action = request.POST.get("action")

        try:
            if action == "run_full_pipeline":

                start = time.perf_counter()

                print(
                    "\n[PIPELINE] Rozpoczęcie procesu",
                    flush=True
                )

                
                print(
                    "[1/4] Pobieranie Open-Meteo...",
                    flush=True
                )

                fetch_and_save_raw_weather()

                
                print(
                    "[2/4] Pobieranie PSE...",
                    flush=True
                )

                fetch_and_save_raw_pse()

                print(
                    "[3/4] Czyszczenie danych...",
                    flush=True
                )

                run_cleaning()

                # ETAP 4 - scalanie danych
                print(
                    "[4/4] Scalanie i zapis danych...",
                    flush=True
                )

                run_merge_and_serving()

                elapsed = time.perf_counter() - start

                print(
                    f"[PIPELINE] Zakończono pomyślnie. "
                    f"Czas: {elapsed:.2f} s",
                    flush=True
                )

                request.session["pipeline_success"] = (
                    f"Sukces! Potok danych wykonany pomyślnie. "
                    f"Czas wykonania: {elapsed:.2f} s."
                )

            else:
                request.session["pipeline_error"] = (
                    "Nieznana akcja."
                )

        except Exception as exc:

            logger.exception(
                "Błąd uruchamiania pipeline"
            )

            request.session["pipeline_error"] = (
                f"Błąd w potoku: {exc}"
            )

        return redirect("index")

    # dashboard
    context = {}

    if "pipeline_success" in request.session:
        context["message"] = request.session.pop(
            "pipeline_success"
        )

    if "pipeline_error" in request.session:
        context["error"] = request.session.pop(
            "pipeline_error"
        )

    # Sprawdzenie istnienia końcowego pliku CSV
    if not SERVING_PATH.is_file():

        context["data_warning"] = (
            "Brak pliku serving/weather_pse_merged.csv. "
            "Uruchom potok danych."
        )

    else:

        try:
            df = pd.read_csv(
                SERVING_PATH,
                low_memory=False
            )

            context.update(
                build_dashboard(df)
            )

        except Exception:

            logger.exception(
                "Błąd odczytu lub obliczeń dashboardu"
            )

            context["data_warning"] = (
                "Nie udało się odczytać danych CSV. "
                "Szczegóły znajdują się w terminalu Django."
            )

    return render(request, "index.html", context)

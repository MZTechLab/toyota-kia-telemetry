import asyncio
from werkzeug.security import check_password_hash
from functools import lru_cache
import json
import logging
import os
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, request, abort, jsonify, send_file
from loguru import logger
from pytoyoda.client import MyT
from waitress import serve

logger.remove()
logging.disable(logging.WARNING)
os.umask(0o077)
root = Path(os.getenv("DATA_DIR", "/data"))
config = root / "settings.json"
if not config.exists():
    raise SystemExit("Najpierw uruchom konfigurację przez setup.py")
settings = json.loads(config.read_text())
users = settings["users"]
allow_commands = os.getenv("ALLOW_COMMANDS") == "1"

@lru_cache(maxsize=2)
def valid(username, password):
    if username not in users or not check_password_hash(users[username], password):
        raise ValueError
    return True


csrf = secrets.token_urlsafe(32)
interval = max(300, int(os.getenv("INTERVAL", "600")))
cooldown = max(0, int(os.getenv("WAKE_SECONDS", "3600")))
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
guard = threading.Lock()
event = threading.Event()
state = dict(status="Oczekiwanie na konfigurację", busy=False, wake="", pending=False)
commands = {
    "Zamki drzwi": "door_lock_capable door_lock_unlock_capable dlock_unlock_capable",
    "Światła awaryjne": "hazard_capable",
    "Sygnał dźwiękowy": "horn_capable buzzer_capable",
    "Klimatyzacja": "climate_capable climate_start_engine econnect_climate_capable acsetting_enabled",
    "Silnik": "remote_engine_start_stop estart_stop_capable estart_enabled",
    "Szyby": "power_windows_capable power_window_capable",
    "Bagażnik": "trunk_lock_unlock_capable trunk_capable",
    "Reflektory": "head_light_capable lights_capable",
    "Wentylacja": "ventilator_capable",
    "Odszukanie pojazdu": "vehicle_finder vehicle_finder_capable",
}


@contextmanager
def db():
    conn = sqlite3.connect(root / "telemetry.db", timeout=10)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


with db() as con:
    for table in ("samples", "trips", "routes"):
        con.execute(f"CREATE TABLE IF NOT EXISTS {table}(t INTEGER PRIMARY KEY, payload TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS wake(t INTEGER PRIMARY KEY, result TEXT)")


def stamp(dt):
    return int(dt.timestamp()) if dt else None


def snapshot(car):
    dashboard, loc, lock = car.dashboard, car.location, car.lock_status
    flags = set()
    for name in ("features", "extended_capabilities", "remote_service_capabilities"):
        group = getattr(car._vehicle_info, name, None)
        if hasattr(group, "model_dump"):
            flags.update(k for k, v in group.model_dump().items() if v is True)
    readings = {}
    for key, label in zip(("driver_seat", "passenger_seat", "driver_rear_seat",
                           "passenger_rear_seat", "trunk", "hood"),
                          ("Kierowca", "Pasażer", "Tył lewy", "Tył prawy", "Bagażnik", "Maska")):
        door = lock.hood if lock and key == "hood" else getattr(lock.doors, key, None) if lock else None
        window = getattr(lock.windows, key, None) if lock else None
        readings[label] = [getattr(door, "closed", None), getattr(door, "locked", None),
                           getattr(window, "closed", None)]
    warnings = dashboard.warning_lights if dashboard else None
    return dict(km=dashboard.odometer if dashboard else None,
                fuel=dashboard.fuel_level if dashboard else None,
                remaining=dashboard.fuel_range if dashboard else None,
                warnings=len(warnings) if warnings is not None else None,
                position=[loc.latitude, loc.longitude, stamp(loc.timestamp)] if loc else None,
                doors=readings, updated=stamp(lock.last_updated) if lock else None,
                commands={k: bool(flags.intersection(v.split())) for k, v in commands.items()},
                subscription=car._vehicle_info.remote_subscription_status, flags=sorted(flags))


def trip_data(trip):
    avg = trip.average_fuel_consumed
    if getattr(trip._trip.summary, "fuel_consumption", None) is None:
        avg = None
    return dict(km=trip.distance, ev=trip.ev_distance, avg=avg,
                minutes=round(trip.duration.total_seconds()/60) if trip.duration else None)


def wake_result(message):
    state["wake"] = message
    with db() as conn:
        conn.execute("UPDATE wake SET result=? WHERE t=(SELECT max(t) FROM wake)", (message,))


async def wake(car):
    before = car.lock_status.last_updated if car.lock_status else None
    response = await car.refresh_status()
    code = getattr(response.payload, "return_code", None)
    if code != "000000":
        wake_result("Brak akceptacji przez API. Kod " + str(code))
        return
    wake_result("Toyota przyjęła żądanie. Czekam na nowszy stan.")
    for _ in range(3):
        await asyncio.sleep(10)
        await car.update(only=["status"])
        after = car.lock_status.last_updated if car.lock_status else None
        if before and after and after > before:
            wake_result("Toyota przyjęła żądanie i zwróciła nowszy stan.")
            return
    wake_result("Żądanie przyjęte. Nie potwierdzono zmiany czasu stanu w ciągu 30 s.")


async def collect(car, test=False):
    await car.update(only=["telemetry", "health_status", "location", "status"])
    if test:
        await wake(car)
    data = snapshot(car)
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO samples VALUES(?,?)", (int(time.time()), json.dumps(data)))
    trips = await car.get_recent_trips(limit=50)
    with db() as conn:
        for trip in trips:
            if trip.start_time:
                conn.execute("INSERT OR REPLACE INTO trips VALUES(?,?)",
                             (stamp(trip.start_time), json.dumps(trip_data(trip))))
    with db() as conn:
        known = {row[0] for row in conn.execute("SELECT t FROM routes")}
    for trip in [t for t in trips if t.start_time and stamp(t.start_time) not in known][:15]:
        try:
            await car._load_routes([trip._trip])
            points = [[p.lat, p.lon] for p in trip.route or [] if p.lat is not None and p.lon is not None]
            if len(points) >= 2 or time.time()-stamp(trip.start_time)>86400:
                with db() as conn:
                    conn.execute("INSERT OR REPLACE INTO routes VALUES(?,?)",
                                 (stamp(trip.start_time), json.dumps(points)))
            await asyncio.sleep(1)
        except Exception:
            return "Nie udało się pobrać trasy GPS"
    return "Odczyt częściowy" if car._endpoint_errors else "Połączono z MyToyota"


async def worker():
    client = car = None
    while True:
        event.clear()
        if not config.exists():
            await asyncio.to_thread(event.wait, 5)
            continue
        with guard:
            test = state["pending"]
            state.update(busy=True, pending=False, status="Pobieranie danych…")
        try:
            async with asyncio.timeout(150):
                if not client:
                    client = MyT(**settings["account"], brand="T")
                    await client.login()
                    cars = [c for c in await client.get_vehicles() if c]
                    if len(cars) != 1:
                        raise ValueError("vehicle count")
                    car = cars[0]
                state["status"] = await collect(car, test)
        except Exception as exc:
            state["status"] = ("Wymagany jeden samochód na koncie" if str(exc) == "vehicle count"
                               else "Błąd odczytu • " + type(exc).__name__)
            if test and state["wake"].startswith(("Zlecono", "Toyota przyjęła żądanie. Czekam")):
                wake_result(state["wake"] + " Test przerwany. Sprawdź połączenie.")
            if client:
                try:
                    await client.aclose()
                except Exception:
                    pass
            client = car = None
        finally:
            state["busy"] = False
        await asyncio.to_thread(event.wait, interval)


@app.before_request
def protect():
    header = request.authorization
    try:
        if not header or header.type != "basic":
            raise ValueError
        valid(header.username, header.password or "")
    except ValueError:
        return "", 401, {"WWW-Authenticate": 'Basic realm="Toyota"'}
    if request.method == "POST" and request.headers.get("X-CSRF") != csrf:
        abort(403)


@app.after_request
def secure(response):
    response.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY",
                             "Referrer-Policy": "strict-origin-when-cross-origin", "X-Content-Type-Options": "nosniff",
                             "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
    return response


@app.get("/")
def index():
    return send_file("index.html")


@app.get("/api")
def api():
    with db() as conn:
        def rows(table, count):
            return [dict(t=t, **json.loads(payload)) for t, payload in conn.execute(
                f"SELECT * FROM {table} ORDER BY t DESC LIMIT ?", (count,))]
        last = conn.execute("SELECT * FROM wake ORDER BY t DESC LIMIT 1").fetchone()
        samples = rows("samples", 1008)
        # Starsze punkty wykresu nie wymagają współrzędnych ani listy uprawnień.
        samples[1:] = [{key: item[key] for key in ("t", "fuel", "remaining", "km")}
                       for item in samples[1:]]
        return jsonify(admin=allow_commands, configured=config.exists(), csrf=csrf, interval=interval, cooldown=cooldown, state=state,
                       samples=samples, trips=rows("trips", 100), last=last)


@app.get("/route/<int:t>")
def route(t):
    with db() as conn:
        row = conn.execute("SELECT payload FROM routes WHERE t=?", (t,)).fetchone()
    return jsonify(json.loads(row[0]) if row else [])


@app.post("/wake")
def request_wake():
    if not allow_commands:
        abort(403)
    with guard, db() as conn:
        if state["busy"] or state["pending"] or not config.exists():
            abort(409)
        row = conn.execute("SELECT payload FROM samples ORDER BY t DESC LIMIT 1").fetchone()
        if not row or "vehicle_status" not in json.loads(row[0])["flags"]:
            abort(409)
        now = int(time.time())
        if conn.execute("SELECT 1 FROM wake WHERE t>?", (now-cooldown,)).fetchone():
            abort(429)
        state.update(pending=True, wake="Zlecono test odświeżenia.")
        conn.execute("INSERT INTO wake VALUES(?,?)", (now, state["wake"]))
    event.set()
    return "", 202


if __name__ == "__main__":
    threading.Thread(target=lambda: asyncio.run(worker()), daemon=True).start()
    serve(app, host="0.0.0.0", port=8080, max_request_body_size=4096)

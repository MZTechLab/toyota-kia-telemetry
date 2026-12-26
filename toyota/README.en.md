[Polski](README.md) · **English**

# Toyota · MyToyota EU

[Connect your account](../README.en.md#mytoyota) · [Local dashboard](http://127.0.0.1:8787/)

![Dashboard with sample readings](../docs/toyota.png)

## Toyota maps

Select **Mapa** next to a trip. Green marks the start, orange marks the end and the blue line follows the recorded GPS points.

![Example route across Warsaw](../docs/toyota-route-en.png)

Use **Pokaż ostatni parking** to find the last reported parking location. The time above the map indicates when that position was recorded.

![Example parking location](../docs/toyota-parking-en.png)

*These English previews use a simulated Warsaw trip calculated with [OSRM](https://project-osrm.org/). Map and data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The dashboard itself is in Polish.*

## Tests on a 2022 C-HR 1.8 Hybrid

- The cloud returned mileage, fuel level, range, warnings, parking location, trip tracks, lock readings and window status. A closed door can still be unlocked. A dash indicates missing data.
- Toyota accepted a wake request and returned a newer report. Separate tests of locking and unlocking returned `CTP-REMOTE-40014`. The vehicle profile did not advertise remote locks. The dashboard lists reported capabilities and only offers a manual status refresh.

## Reading the statistics

![Example hybrid driving summary](../docs/toyota-statystyki.png)

The summary uses the latest 100 visible trips. The 7-day and 30-day filters narrow that list. Fuel use in liters is estimated from distance multiplied by consumption in L/100 km and divided by 100. Average consumption is weighted by distance. The EV share uses only trips with EV distance readings. The text below the bar shows how many trips contributed to each calculation.

## Synchronization

- [pytoyoda](https://github.com/pytoyoda/pytoyoda) 7.0.4 retrieves up to 50 recent trips within 90 days. The dashboard updates trips by start time and downloads up to 15 missing tracks per cycle. For trips over a day old, an empty track may be stored without further retries.
- The chart covers up to 1,008 readings. Authenticated requests to `GET /api` retrieve status and history. `GET /route/<unix_start_time>` returns GPS points.
- Once you [enable commands](../README.en.md#privacy-and-controls), **Odśwież stan z auta** requests a fresh report. The dashboard checks the timestamp three times at 10-second intervals. Cloud acceptance alone does not confirm that the car responded.

In `toyota/.env`, set `INTERVAL=600` for the polling delay (minimum 300 seconds) or `WAKE_SECONDS=3600` for manual wake requests. The one-hour default is a dashboard setting intended to limit use of the 12 V battery. Apply changes with `docker compose up -d` from the Toyota directory.

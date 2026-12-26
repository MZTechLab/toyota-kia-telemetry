[Polski](README.md) · **English**

# Toyota and Kia telemetry with Docker

Two independent web dashboards for European **MyToyota** and **Kia Connect** accounts. Each dashboard reads vehicle data from the manufacturer's cloud and stores history in a local SQLite database. Run either or both with Docker Compose. No Home Assistant or OBD adapter is required.

[Connect your account](#connect-your-account) · [Toyota field notes](toyota/README.en.md) · [Kia field notes](kia/README.en.md) · [Privacy and controls](#privacy-and-controls)

![Toyota dashboard with sample fuel, range, mileage and door readings](docs/toyota.png)

*The interface is in Polish. English labels were added to the map previews for this guide. All screenshots use synthetic data, with no owner locations or vehicle identifiers.*

## Toyota maps

Select **Mapa** next to a trip. The green marker shows the start and the orange marker shows the destination. The blue line connects the GPS points reported by MyToyota.

![Example trip across Warsaw with start and end markers](docs/toyota-route-en.png)

Select **Pokaż ostatni parking** to zoom in on the last reported parking location. Check the timestamp above the map. The car may have moved since that report.

![Example parking location near Warsaw National Stadium](docs/toyota-parking-en.png)

*This Warsaw example uses a simulated route calculated with [OSRM](https://project-osrm.org/). Map and data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).*

## What worked in testing

| Feature | Toyota C-HR 1.8 Hybrid, 2022 | Kia ProCeed, 2020 |
|---|---|---|
| Vehicle status | Mileage, fuel, range, locks and windows | Mileage, range, 12 V battery, locks and tire pressure warnings |
| Trip history | GPS tracks, EV distance and fuel consumption | Distance, driving and idle time, average and maximum speeds, CSV export |
| Maps | Last parking location and trip tracks | Recorded positions without full trip tracks |
| Commands | Wake confirmed. The API rejected locking and unlocking. | A fresh report confirmed locking. Unlocking remains unconfirmed. |

These results came from two cars during development. Equipment, region, subscription and API version affect availability. The libraries are unofficial and the project is independent of the manufacturers.

![Kia trip history, daily distances and CSV export](docs/kia-podroze.png)

## Connect your account

1. Check that the manufacturer's mobile app shows your car and current data. Each dashboard expects **one vehicle per account**. You need your manufacturer account email and password. The wizard cannot handle interactive SSO or extra OTP prompts.
2. Install Git, Docker with BuildKit and Docker Compose v2. Copy the URL from **Code → HTTPS** and replace `REPOSITORY_URL` below.

```bash
git clone REPOSITORY_URL
cd toyota-kia-telemetry
```

3. Run the relevant commands from the repository root. The wizard prompts for the manufacturer email and password first, then a **new dashboard username and a different password** of at least 12 characters. Password input is hidden.

### MyToyota

```bash
docker compose -f toyota/compose.yaml build
docker compose -f toyota/compose.yaml run --rm toyota python setup.py
docker compose -f toyota/compose.yaml up -d
```

Open the [Toyota dashboard](http://127.0.0.1:8787/) and use your new dashboard credentials.

### Kia Connect

```bash
docker compose -f kia/compose.yaml build
docker compose -f kia/compose.yaml run --rm kia python setup.py
docker compose -f kia/compose.yaml up -d
```

Open the [Kia dashboard](http://127.0.0.1:8788/). Read-only setup does not require the Kia PIN. Older trips load in batches.

### Everyday use

The server keeps collecting data when you close your browser. The default delay between collection cycles is 600 seconds. The page checks the server every 30 seconds. A cloud reading may be older than the time it was retrieved. Reloading the page cannot force a new report from an offline car.

- **Change credentials** by running `docker compose -f toyota/compose.yaml stop`, repeating the setup command and running the start command again. Use the Kia Compose file for Kia.
- **Login trouble** — HTTP 401 refers to your dashboard login. If the dashboard reports a data error, check the manufacturer account and cloud connection. Inspect `docker compose -f toyota/compose.yaml logs --tail 30` or the Kia equivalent. Redact logs before sharing.
- **Update** with `git pull --ff-only`, then `docker compose -f kia/compose.yaml up -d --build` or the Toyota equivalent.

## Privacy and controls

Both dashboards default to **read-only** and bind to localhost. Use an SSH tunnel or HTTPS with access controls for remote access. HTTP Basic Auth alone does not encrypt traffic.

To enable commands, create a file named `.env` inside the chosen brand directory and add `ALLOW_COMMANDS=1`. Run `docker compose up -d` from that directory. Set it back to `0` and repeat the command to disable controls. Enabling commands gives every signed-in dashboard user access to controls that can physically affect the vehicle. Review the brand guide first.

- Separate volumes named `telemetry-toyota_telemetry` and `telemetry-kia_telemetry` hold settings and history. The file `/data/settings.json` contains the **plaintext manufacturer password** and a hash of the dashboard password. Docker administrators can read the file. The database at `/data/telemetry.db` contains private readings and locations. Keep volumes, backups, exports and API responses private.
- History is retained indefinitely. Running `docker compose down -v` removes the project volume. Use a separate database when switching vehicles.
- Opening a map requests tiles from [OpenStreetMap](https://www.openstreetmap.org/copyright). The provider can see which area you request. [Leaflet and its license](static/LICENSE) are included.

## Source

Each brand directory contains its Flask and Waitress server, SQLite collection logic, web interface, Dockerfile and Compose configuration. The dashboards share the setup wizard and Leaflet assets. Integrations use [pytoyoda](https://github.com/pytoyoda/pytoyoda) and [hyundai_kia_connect_api](https://github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api).

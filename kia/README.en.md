[Polski](README.md) · **English**

# Kia · Kia Connect EU

[Connect your account](../README.en.md#kia-connect) · [Local dashboard](http://127.0.0.1:8788/)

![Kia overview with sample readings](../docs/kia.png)

## Tests on a 2020 ProCeed

**Samochód** shows mileage, range, 12 V battery, engine state, doors, locks, hood, trunk, climate and warnings. The test car returned low-fuel and tire pressure warnings. Fuel percentage and pressure in bars were unavailable.

**Mapa** shows positions collected since installation, grouping identical coordinates. Red marks the latest position. The trip history did not include full GPS tracks.

**Dane API** lets you filter readings by field name. Try `battery`, `door`, `fuel` or `tire`. The results can contain private information.

## Trips and export

![Example Kia monthly summary and trips](../docs/kia-podroze.png)

In **Podróże**, select a month to see daily distances, driving and idle times, and speeds. **Pobierz CSV** exports the details loaded so far for that month. The monthly summary can appear before the trip table is complete. Each cycle imports up to 12 days of detail, looking back up to 12 months depending on availability. The chart and map cover up to 1,008 readings.

The dashboard uses a [pinned library revision](https://github.com/Hyundai-Kia-Connect/hyundai_kia_connect_api/tree/8425312e9acc630cc0b4c35d75bf66de7bd4e887). European region 9 provides current status and most commands. Region 1 handles trip history and navigation destinations. The application compares VINs across interfaces. Trip synchronization can fail independently of status readings.

## Optional controls

Read [how to enable commands](../README.en.md#privacy-and-controls) first. A green border indicates advertised support. A question mark indicates an unknown capability. Check that the area around the car is clear before sending any command, particularly when moving windows.

| Control | Test result or limitation |
|---|---|
| Wybudź auto | Requests a new status report. The dashboard does not ask for a PIN for this action. |
| Zarygluj drzwi | A fresh report after the command confirmed all four doors were locked. |
| Odrygluj drzwi | No fresh report confirmed unlocking during the test. |
| Front or all windows | Close, open and vent options. The profile reported control support but did not return window positions. Physical operation is unconfirmed. |
| Valet and lights off | Advertised, not physically tested. Valet mode is intended for handing the car to someone else. |
| Navigation destination | Enter latitude and longitude separated by a comma, using decimal points. Delivery remains unconfirmed. |
| Hazard lights and horn | The test vehicle did not advertise support. |

Except for waking the car, the dashboard prompts for the Kia PIN. It checks for 4–8 digits and passes the PIN to the library for the operation without storing it in the database. If you have forgotten it, check your Kia App profile. The dashboard enforces a 20-second interval between attempts.

For locking and unlocking, the panel checks the report timestamp and four door locks for about 30 seconds. This does not cover the trunk. If the result is uncertain, check Kia App or the car before retrying. The log shows the latest 20 entries.

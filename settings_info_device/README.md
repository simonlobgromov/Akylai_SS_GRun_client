# settings_info_device

This module collects device telemetry (volume, battery, charge status, geolocation) and applies device settings received from the server.

## Contents
- `about_me.py` — collects device info via shell/system queries and optional IP geolocation.
  - Class `DeviceInfo`
    - `get_info()` — populates `self.info` with `device_params` and `geo_info`.
    - `save_json_info()` — writes `self.info` to `./settings_info_device/device_info.json`.
- `make_settings.py` — applies settings pushed by the server.
  - Class `MakeSettings(settings_config: list)`
    - `set_volume(value)` — sets volume via `amixer`.
    - `__call__()` — iterates through tasks and dispatches to matching methods.
- `device_info.json` — sample output file created by `DeviceInfo.save_json_info()`.
- `__init__.py` — package init (empty).

## DeviceInfo schema
`DeviceInfo.get_info()` produces a dictionary with the following structure:
```json
{
  "device_params": {
    "volume": 70,
    "power_capacity": 82,
    "charging_device": "Charging"
  },
  "geo_info": { /* geojson from geocoder.ip('me') */ }
}
```
Notes:
- `volume` is taken from `amixer get 'Speaker Driver'` and scaled internally.
- `power_capacity` and `charging_device` are read from `/sys/class/power_supply/bq27441-0/`.
- `geo_info` is obtained via `geocoder.ip('me')` and requires internet access.

### How info is collected (about_me.py)
- Volume: `amixer get 'Speaker Driver' | grep -o '[0-9]*%' | head -n 1`
- Battery capacity: `cat /sys/class/power_supply/bq27441-0/capacity`
- Charging status: `cat /sys/class/power_supply/bq27441-0/status`
- Geolocation: `geocoder.ip('me')` (GeoJSON payload)

Example usage:
```python
from settings_info_device.about_me import DeviceInfo

info = DeviceInfo()
info.get_info()
print(info.info)
info.save_json_info()
```

## Applying settings from the server (MakeSettings)
The server may return a list of tasks in the `X-Settings` response header (parsed as JSON in `app.py`). Each task is a dict with `task` (method name) and `args` (keyword args):
```json
[
  { "task": "set_volume", "args": { "value": 70 } }
]
```
- `MakeSettings(settings_config)` loads this list and, when called, dispatches to matching methods.
- Current implementations:
  - `set_volume(value)` → runs `amixer set 'Speaker Driver' <percent>%` with an internal 0.9 scaling factor.

Example:
```python
from settings_info_device.make_settings import MakeSettings

settings = [
  {"task": "set_volume", "args": {"value": 70}}
]
MakeSettings(settings)()
```

## Dependencies and system requirements
- Python: `geocoder` (for IP geolocation)
- OS utilities: `amixer` (ALSA)
- Battery sysfs:
  - `/sys/class/power_supply/bq27441-0/capacity`
  - `/sys/class/power_supply/bq27441-0/status`
- Network connection required for `geocoder.ip('me')`.

## Permissions
- Reading battery status/capacity may require elevated permissions depending on the image.
- `amixer` requires ALSA to be installed and the correct control name (`'Speaker Driver'`).

## Integration in the app
- `app.py` starts a background thread to run `DeviceInfo.get_info()` in parallel with recording.
- The resulting dict is sent in the request header `X-Device-Config` to the server.
- The app parses `X-Settings` from the server response and executes `MakeSettings` to apply changes (e.g., volume).

## Troubleshooting
- `amixer: Unable to find simple control 'Speaker Driver'`:
  - The control name differs on your hardware. Run `amixer scontrols` and update the name in `about_me.py` and `make_settings.py`.
- Battery files not found under `/sys/class/power_supply/bq27441-0/`:
  - The path is hardware‑specific. Adjust file paths in `about_me.py`.
- Geolocation failures/timeouts:
  - Ensure internet access; consider adding timeouts and error handling if needed.
- Settings not applied:
  - Verify the server returns a valid JSON list in `X-Settings` and that task names match methods in `MakeSettings`.

## Extending
- Add new device parameters in `DeviceInfo.get_info()` and corresponding serialization in `save_json_info()`.
- Add new setting methods in `MakeSettings` (e.g., display brightness, mic gain). Ensure the server emits matching `task` names and args. 
import geocoder
import subprocess
import json

class DeviceInfo:
    def __init__(self):
        self.info = None

    def get_info(self)->None:
        """
        Collects device parameters and geolocation information, 
        then saves it as a JSON file.

        This function performs the following tasks:
        1. Retrieves the current device volume using `amixer`.
        2. Fetches the battery power capacity from the system file `/sys/class/power_supply/bq27441-0/capacity`.
        3. Obtains geolocation information using the `geocoder` library.
        4. Constructs a dictionary containing device parameters (volume and power capacity) and geolocation info.
        5. Saves the collected information to a JSON file named `device_info.json`.

        Returns:
            None: The function does not return any value. It writes the output to `device_info.json`.

        Notes:
            - The `amixer` utility is used for retrieving the device volume. Ensure ALSA is installed and configured.
            - The power capacity is read from the specific system path `/sys/class/power_supply/bq27441-0/capacity`. 
            The path may vary depending on the hardware configuration.
            - The `geocoder.ip('me')` method requires an active internet connection to fetch geolocation data.
        """

        geo_info = geocoder.ip('me')
        get_volume = "amixer get 'Speaker Driver' | grep -o '[0-9]*%' | head -n 1"
        get_charging_device = "cat /sys/class/power_supply/bq27441-0/status"
        get_power_capacity = "cat /sys/class/power_supply/bq27441-0/capacity"
        volume = subprocess.run(get_volume, shell=True, check=True, text=True, capture_output=True).stdout.strip().replace('%', '')
        power_capacity = subprocess.run(get_power_capacity, shell=True, check=True, text=True, capture_output=True).stdout.strip()
        charging_device = subprocess.run(get_charging_device, shell=True, check=True, text=True, capture_output=True).stdout.strip()


        self.info  = {'device_params': {	'volume': round(int(volume)*10/9),
                                        'power_capacity': int(power_capacity),
                                        'charging_device':charging_device},
                                        'geo_info': geo_info.geojson
                            }

    def save_json_info(self)->None:
        if self.info:
            filename = "./settings_info_device/device_info.json"
            with open(filename, "w") as json_file:
                json.dump(self.info, json_file, indent=4)
        else:
            raise ValueError("Device info is not available")



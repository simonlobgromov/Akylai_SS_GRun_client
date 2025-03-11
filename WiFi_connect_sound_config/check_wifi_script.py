import subprocess

def check_wifi_connection():
    result_text = ''
    try:
        result = subprocess.run(['iwconfig'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if result.returncode == 0:
            lines = result.stdout.split('\n')
            for line in lines:
                if 'ESSID' in line:
                    if 'off/any' not in line:
                        ssid = line.split('ESSID:')[1].strip().strip('"')
                        print(f"Connected to WiFi network: {ssid}")
                        return True
            print("No active WiFi connection found.")
            return False
        else:
            print(f"Error checking WiFi connection: {result.stderr}")
            return False
    except Exception as e:
        print(f"An exception occurred: {e}")
        return False
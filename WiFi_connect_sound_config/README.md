# WiFi_connect_sound_config

Acoustic Wi‑Fi provisioning subsystem for the AkylAI device. This module lets the speaker join a Wi‑Fi network without a keyboard or display: the device listens for an audio payload carrying `SSID` and `password`, decodes it, appends a `network{}` block to `wpa_supplicant.conf`, and reboots.

## Contents
- `check_wifi_script.py` — Wi‑Fi connectivity probe using `iwconfig`. Returns `True` when an active ESSID is found, otherwise `False`.
- `config_listener.py` — Main acoustic provisioning listener.
  - Class `WiFiListener`:
    - `listen_WiFi()` — opens the mic, detects the start of an encoded message, records a short window, builds a mel‑spectrogram, and decodes to text.
    - `add_network_configuration(row_wifi_conf)` — appends a `network{}` stanza to `wpa_supplicant.conf` and calls `reboot`.
    - `__call__()` — plays an instruction sound, loops listen → decode → write config; on failure plays an error sound and retries.
- `utils.py` — DSP utilities and the core decoder:
  - `int16_to_float32` — PCM16 to float32 normalization.
  - `slicing` — frame the mel‑spectrogram into per‑symbol windows.
  - `decoder(code, threshold)` — converts a WAV array into text by mapping dominant mel‑bin peaks to characters using `mel_ind_for_symbol`.
- `decoder.py` — standalone demo script for manual testing of capture and decoding.

## How it works
1. Microphone capture at `RATE=16000`, `CHUNK=1280` (mono, `Int16`).
2. Start detection: compute mel‑spectrogram in the 1–7.5 kHz band and look for energy crossing a small threshold on high bins.
3. Record a fixed window up to `DURATION` seconds (default 10 s) with an initial stabilization skip `count_pass_chunk`.
4. Decode: WAV → mel‑spectrogram → slice into symbol frames → find two dominant peaks per frame → map to a character using `mel_ind_for_symbol`.
5. Expected plaintext payload: `SSID:<name>Pass:<password>`.
6. Construct a block and append to `wpa_supplicant.conf`:
   ```
   network={
       ssid="<name>"
       psk="<password>"
   }
   ```
   Then reboot to apply.

### Parameters and heuristics
- In `config_listener.py`:
  - Capture: `RATE=16000`, `CHUNK=1280`, `DURATION=10`.
  - `threshold=5` — energy gate for start detection and slicing; increase in noisy environments.
  - `count_pass_chunk=4` — number of initial chunks ignored before analysis.
  - Mel‑spectrogram: `n_fft=512`, `hop_length=128`, `n_mels=128`, `f_min=1000`, `f_max=7500`.
- In `utils.py`:
  - `sr=16000`, lookup table `mel_ind_for_symbol` maps a pair of mel‑bin indices to a character.
  - `decoder(code, threshold)` uses `slicing()` and `scipy.signal.find_peaks` with a 90th‑percentile height threshold per frame.

## System requirements
- Python deps provided at project level: `pyaudio`, `torch`, `torchaudio`, `numpy`, `scipy`.
- OS utilities: `iwconfig`, `reboot`.
- Write access to `wpa_supplicant.conf` and permission to reboot.
- Config path: `WiFiListener.wpa_supplicant_conf_path` is set to `../../etc/wpa_supplicant.conf` (relative to this file) — validate on your image.

## Typical device flow
1. The main app (`app.py`) checks Wi‑Fi using `check_wifi_connection()`.
2. If not connected, it runs `WiFiListener()`:
   - Plays `wifi_instruction` sound.
   - Waits for an acoustic code broadcast by a provisioning tool/app.
   - On success, appends the network config and reboots.
3. After reboot, networking comes up and the main loop resumes.

## Manual usage and debugging
- Quick Wi‑Fi probe:
  ```bash
  python -c "from check_wifi_script import check_wifi_connection as c; print(c())"
  ```
- Run the demo decoder (records from mic, prints the result):
  ```bash
  python decoder.py
  ```
- Minimal embedding example:
  ```python
  from WiFi_connect_sound_config.config_listener import WiFiListener

  class DummyLogger:
      def info(self, m): print(m)
      def error(self, m): print(m)

  class DummySound:
      def play_system_sound(self, task): print(f"SOUND: {task}")

  WiFiListener(DummyLogger(), DummySound())()
  ```

## Acoustic payload format
- Each symbol is encoded by two prominent frequency peaks in mel space.
- The sender must emit the string `SSID:<name>Pass:<password>` using the same bin mapping (`mel_ind_for_symbol`) and frame timing as the decoder expects.
- There is no integrity check or encryption in this basic implementation (see Security).

## Security considerations
- Transmitting SSID/password over audio is an open channel. For production:
  - Add integrity (CRC/HMAC) to the payload.
  - Add symmetric encryption and a key exchange.
  - Limit listening time and number of attempts.

## Tuning tips
- Noisy/echoey environment → raise `threshold`, lower mic gain, shorten distance to the source.
- Start not detected → lower `threshold` or `count_pass_chunk`.
- Unstable decoding → ensure the sender uses stable tones and sufficient per‑symbol duration.

## Known limitations
- Simple energy gate and peak matching are susceptible to noise and music.
- No checksum/ACK; failures rely on retry loop with error sound.
- `wpa_supplicant.conf` is appended blindly; duplicates are not pruned.

## Code pointers
- Connectivity probe: `check_wifi_script.py` → `check_wifi_connection()`
- Listening/recording: `config_listener.py` → `WiFiListener.listen_WiFi()`
- Applying settings: `config_listener.py` → `WiFiListener.add_network_configuration()`
- Decoder: `utils.py` → `decoder()`; symbol map `mel_ind_for_symbol`. 
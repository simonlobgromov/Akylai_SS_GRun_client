![AkylAI Device](./2025-08-11%2020.06.22.jpg)

# AkylAI Smart Speaker Client

## Overview
AkylAI Smart Speaker Client is the on-device software that powers wake-word detection, voice activity detection (VAD), audio recording, acoustic Wi‑Fi provisioning, device telemetry, UX feedback (sounds and animation), and cloud communication for response generation.

This repository contains the client that runs on the device. It listens for the wake word, records a user query with VAD control, sends audio and device context to a server, plays the server’s audio response, and applies settings returned by the server.

- **Wake word**: local, low-latency detection using a compact CRNN over log-mel spectrograms
- **VAD**: local Silero VAD (TorchScript) gating for both wake and recording
- **Recording**: adaptive start/stop based on VAD probability with tolerance
- **Wi‑Fi provisioning**: optional acoustic pairing flow that decodes SSID and password from audio
- **Telemetry**: volume, battery, charge status, and IP-based geolocation
- **UX**: system sounds and fullscreen GIF animation
- **Cloud**: HTTP upload of query audio, server returns TTS audio and optional device settings


## High-level flow
1. On boot, check Wi‑Fi via `iwconfig`. Play a sound indicating connectivity status.
2. Start streaming microphone audio.
3. Gate by VAD; when speech is present, evaluate wake probability over a sliding buffer.
4. If wake-word threshold is met, start the recording scenario:
   - Show animation, concurrently collect telemetry
   - Record speech until VAD-defined end
   - Send WAV bytes to server with device info in header
   - Receive response audio and settings, apply settings, and play audio
   - Terminate the session animation and return to listening
5. If Wi‑Fi is not connected, enter acoustic Wi‑Fi provisioning mode and loop until credentials are received and saved.

```mermaid
sequenceDiagram
  autonumber
  participant Mic as Microphone
  participant VAD as Silero VAD
  participant WW as Wake Model
  participant Rec as Recorder
  participant UI as Animation_Sounds
  participant Srv as Cloud Server

  Mic->>VAD: stream CHUNK=1280 @ 16kHz
  VAD-->>WW: if vad_prob > THRESHOLD_VAD
  WW-->>WW: slide BUFFER_SIZE=13, compute wake prob
  WW-->>UI: if prob >= THRESHOLD_WW -> trigger scenario
  par UI thread
    UI-->>UI: play listening / sending / answer GIF
  and Telemetry thread
    UI-->>Srv: collect DeviceInfo (amixer, battery, geocoder)
  end
  WW->>Rec: start recording (VAD gated)
  Rec-->>WW: stop when trailing silence reached
  WW->>Srv: POST /process_audio (multipart audio, X-Device-Config)
  Srv-->>WW: 200 OK + audio body + X-Settings
  WW->>UI: play response via aplay
  WW->>UI: apply settings

```


## Repository structure
- `app.py`: main loop, wake gating, scenario orchestration, server I/O
- `config.py`: central runtime parameters (audio, thresholds, server URL, system sounds)
- `castom_logger.py`: dual (file + console) logger with millisecond timestamps
- `recorder/record.py`: VAD-driven recording to in-memory WAV bytes
- `VAD_model/vad.py`: Silero VAD wrapper (TorchScript), state reset logic
- `wake_model/model.py`: CRNN wake-word model and log-mel pipeline; `get_proba`
- `wake_model/wake.py`: standalone demo script for wake testing
- `WiFi_connect_sound_config/`: acoustic Wi‑Fi provisioning
  - `config_listener.py`: listens and decodes acoustic payload; writes to WPA and reboots
  - `utils.py`: DSP utilities and decoder (mel-bin → symbol mapping)
  - `decoder.py`: standalone decoder demo script
  - `check_wifi_script.py`: Wi‑Fi connectivity check via `iwconfig`
- `settings_info_device/`: device telemetry and settings application
  - `about_me.py`: volume, battery, charging, geolocation
  - `make_settings.py`: applies server-specified settings (e.g., volume)
- `service_sounds/`: system wavs and player (`aplay`) used for UX
- `animation/`: fullscreen GIF animation loop for UX feedback
- `test.py`, `test_strim/`: local dev/test utilities


## Core components and data flow

### Configuration (`config.Config`)
Key attributes and typical tuning:
- **Audio**: `FORMAT=pyaudio.paFloat32`, `CHANNELS=1`, `RATE=16000`, `CHUNK=1280` (~80 ms)
- **Wake**: `WW_BUFFER_SIZE=13` (≈1.04 s window), `THRESHOLD_WW=0.95`
- **VAD**: `THRESHOLD_VAD=0.7`, `HOLD_COUNT=13`, `TIME_RESET_VAD=10 s`
- **Recording**: `REC_BUFFER_SIZE=5`, `min_time=6 s → MIN_NUM_CHUNKS`, `NUM_EMPTY_END_CHUNKS=15`, `TOLERANCE=3`
- **Models**: `VAD_model_path=./VAD_model/silero_vad_old_1280.jit`
- **Cloud**: `SERVER_URL="http://195.242.13.223:8384/process_audio/"`
- **UX sounds**: `TASK_SOUNDS` mapping used by `SystemSound`

Guidance:
- Increase `THRESHOLD_WW` to reduce false triggers; reduce to improve sensitivity.
- Adjust `THRESHOLD_VAD` and `TOLERANCE` for noisy environments.
- `NUM_EMPTY_END_CHUNKS` lengthens/shortens tail silence required to stop recording.


### Wake word detection (`wake_model/model.py`)
- Model: CRNN with conv → GRU → attention → classifier; loaded from `akylay_kws_V_1.pth`
- Features: log-mel spectrogram (`n_fft=400`, `hop=160`, `n_mels=40`)
- Inference function: `get_proba(audio: torch.Tensor) -> float`
  - Energy normalization to `target_energy` prior to feature extraction
  - Softmax output→ class 1 probability (wake present)
- Streaming usage: `app.py` concatenates a deque of `BUFFER_SIZE` chunks, evaluates when VAD indicates speech.


### Voice Activity Detection (`VAD_model/vad.py`)
- TorchScript Silero VAD loaded at startup; `process_chunk` returns probability [0..1]
- `reset_states()` is called periodically if silence persists for `TIME_RESET_VAD`
- Gating:
  - Wake stage: only evaluate wake model when VAD says speech or while `HOLD_COUNT` is active
  - Recording stage: start when VAD rises; stop after trailing silence with tolerance


### Recording pipeline (`recorder/record.py`)
- Pre-buffering: deque for a small look-back before start
- Start criteria: after `MIN_NUM_CHUNKS` have passed, if `vad_proba > THRESHOLD_VAD` then start, prepend buffer
- Stop criteria: maintain counters for silence (`NUM_EMPTY_END_CHUNKS`) with `TOLERANCE` for transient speech
- Output: in-memory WAV bytes using runtime stream parameters; returned to the caller for upload


### Server interaction (`app.py`)
- `send_file(binary_audio, device_info) -> (response_audio_path, setting_config)`
  - POST `multipart/form-data` with field `audio`; header `X-Device-Config` contains JSON of `DeviceInfo`
  - On `200 OK`: saves body to `./responce_audio/response_audio.wav` and parses `X-Settings` header JSON
  - Any error: logs and raises; caller plays a “no server” sound and resumes
- Response handling:
  - Settings: passed to `MakeSettings`; currently supports `set_volume(value)` via `amixer`
  - Audio: played with `aplay` (blocking) while animation indicates playback state


### Device info and settings (`settings_info_device`)
- `DeviceInfo.get_info()` populates `self.info` with:
  - `device_params.volume` from `amixer 'Speaker Driver'`
  - `device_params.power_capacity` and `charging_device` via `/sys/class/power_supply/bq27441-0/*`
  - `geo_info` via `geocoder.ip('me')`
- `MakeSettings(settings_config)` dispatches by name to methods with args (e.g., `[{'task': 'set_volume', 'args': {'value': 70}}]`)


### Acoustic Wi‑Fi provisioning (`WiFi_connect_sound_config`)
- When `check_wifi_connection()` fails, the device enters provisioning mode.
- `WiFiListener.listen_WiFi()`
  - Opens mic at 16 kHz, `CHUNK=1280`
  - Uses mel-spectrogram (1–7.5 kHz band) and a simple energy gate to detect payload start
  - Records a short window, then decodes with `utils.decoder`
- `utils.decoder(code, threshold)`
  - Computes mel frames and slices into symbol-frames
  - Maps peak indices to characters via `mel_ind_for_symbol` lookup
  - Returns a string like `"SSID:<name>Pass:<password>"`
- `WiFiListener.add_network_configuration(row_wifi_conf)`
  - Appends to `../../etc/wpa_supplicant.conf` a stanza:
    - `network={ ssid="<SSID>" psk="<pass>" }`
  - Calls `reboot`


### UX: Sounds and Animation
- `service_sounds/play_sound.py`: `SystemSound.play_system_sound(task)` executes `aplay` on files from `config.TASK_SOUNDS`:
  - `click`, `no_server_connect`, `no_wifi`, `wifi_instruction`, `faild_decoding`
- `animation/gif.py`: fullscreen GIF playback using OpenCV; reacts to task markers:
  - `recording`, `sending`, `play_answer`, `terminate_session`


### Logging
- `castom_logger.CustomLogger` writes both to console and `app.log` (or `test.log` in `test.py`)
- Format: `timestamp.mmm - name - level - message`
- The app uses `info`, `error`, `critical` strategically across subsystems


## Runtime entry points
- `app.py`: production entrypoint. Also plays Wi‑Fi status sounds at startup.
- `test.py`: development wake/VAD/record/send loop with simpler flow
- `wake_model/wake.py`: wake model demo without VAD gating
- `WiFi_connect_sound_config/decoder.py`: standalone provisioning decoder demo
- `test_strim/test_strim.py`: audio stream echo/capture test


## Dependencies
Pinned and implied dependencies (see `requirements.txt`):
- `PyAudio==0.2.14`
- `torch`, `torchaudio`
- `numpy==1.26.4`, `scipy`
- `pillow` (GIF handling via PIL in animation)
- `geocoder`, `requests`

System utilities expected on the device:
- `aplay`, `amixer` (ALSA)
- `iwconfig` (wireless-tools)
- Battery sysfs at `/sys/class/power_supply/bq27441-0/*`


## Operational assumptions and notes
- The client is designed for a Linux-based device image. macOS/Windows will not satisfy `amixer`, `aplay`, `iwconfig`, or battery sysfs paths.
- `check_wifi_connection()` depends on `iwconfig` output with `ESSID` lines; adapt for NetworkManager if needed.
- Response audio is currently written to `./responce_audio/response_audio.wav` (note the path spelling).
- The Wi‑Fi conf path is set to `../../etc/wpa_supplicant.conf` relative to `config_listener.py`; validate on your device image.
- Geolocation requires internet access; handle timeouts upstream if necessary.


## Extending the system
- Wake model: replace `akylay_kws_V_1.pth` and update `wake_model/model.py` if the architecture changes
- VAD: update `config.VAD_model_path` and thresholds to re-tune gating
- New device settings: implement methods on `MakeSettings` and have the server emit tasks with matching `task` names
- System sounds: add WAV files and register them in `config.TASK_SOUNDS`
- Server URL: update `config.SERVER_URL`


## Known gaps / TODO
- Harden provisioning decoder against noise; add CRC/checks to the acoustic payload
- More robust Wi‑Fi detection across distros (NetworkManager/`nmcli` support)
- Retry/backoff strategy for cloud requests; offline queue
- Unit tests and integration tests for decoder and recorder boundaries
- Graceful handling when `aplay`/`amixer` are unavailable

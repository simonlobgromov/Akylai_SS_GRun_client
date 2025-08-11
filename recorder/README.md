# Voice Recording Module Documentation

## Overview
This code implements voice recording using a Voice Activity Detection (VAD) algorithm. It automatically starts recording when speech is detected and stops after a defined period of silence. The implementation uses PyAudio for audio capture, PyTorch for processing, and includes smart voice‑detection logic.

## Dependencies
- torch
- pyaudio
- scipy.io.wavfile
- collections (deque)

Note: The implementation also uses `io` and the standard `wave` module to assemble the final WAV in memory.

## Key parameters

### Audio configuration
- `FORMAT = pyaudio.paFloat32`: Audio format — 32‑bit floating point
- `CHANNELS = 1`: Mono recording
- `RATE = 16000`: Sample rate 16 kHz
- `CHUNK = 1280`: Number of samples per audio chunk (block)
- `PATH = './recorder/recording.wav'`: Default save path (if you choose to persist to disk)

### Recording control parameters
- `REC_BUFFER_SIZE = 5`: Size of the ring buffer that keeps the last audio chunks
- `min_time = 6`: Minimum recording duration in seconds
- `MIN_NUM_CHUNKS`: Computed minimum number of chunks based on `min_time`
  - Formula: `min_time * RATE / CHUNK`
  - Ensures minimal recording length

### Voice detection parameters
- `THRESHOLD_VAD = 0.7`: VAD probability threshold (0.0 to 1.0)
- `NUM_EMPTY_END_CHUNKS = 20`: Number of quiet chunks required to stop recording
- `TOLERANCE = 3`: Tolerance for short periods of silence during speech

## Main recording loop

### Loop algorithm
1. Initialization of buffers and flags:
   - `buffer`: a ring buffer that holds the last audio chunks prior to start
   - `audio`: list holding recorded audio chunks
   - `start_critery`: flag indicating that recording has started
   - `stop_critery`: flag indicating that recording has finished

2. Recording process:
   ```python
   while True:
       # Read an audio chunk
       data = communication.stream.read(communication.CHUNK)
       chunk = torch.frombuffer(data, dtype=torch.float32)
   ```

3. Voice logic:
   - If recording has already started (`start_critery = True`):
     - Append the chunk to the main recording buffer
     - Check VAD probability
     - If voice is not detected (below `THRESHOLD_VAD`):
       - Decrease the counter of empty end chunks
       - When it reaches zero, stop recording
     - If voice is detected:
       - Reset the empty‑end counter (with `TOLERANCE` applied)
   
   - If recording has not started yet:
     - Append the chunk to the ring buffer
     - Check the minimum time condition
     - When voice is detected, start the recording and prepend the buffered audio

4. Finish recording:
   - Join all recorded chunks
   - Save to a WAV file or return in‑memory bytes

### Operational specifics

1. Pre‑buffer
   - Stores the last few chunks before the start trigger
   - Ensures the beginning of the utterance is not lost

2. Smart end‑of‑speech detection
   - Uses tolerance for short pauses
   - Requires a sufficiently long silence tail to stop

3. False‑trigger protection
   - `TOLERANCE` ignores short gaps
   - System requires a stable signal to start recording

### Parameter tuning
For best performance adjust:
- `THRESHOLD_VAD`: increasing makes the detector less sensitive
- `NUM_EMPTY_END_CHUNKS`: increasing allows longer pauses before stop
- `TOLERANCE`: increasing makes the system more robust to short pauses
- `REC_BUFFER_SIZE`: controls how much pre‑speech audio is retained

## Usage example

Minimal example using the current `Recording` class API from `recorder/record.py`:
```python
from recorder.record import Recording
from VAD_model.vad import SileroVAD
from config import Config
from castom_logger import CustomLogger

# App-level stream should expose: .stream (PyAudio stream), CHUNK, CHANNELS, RATE, FORMAT, and .audio (PyAudio)
from app import Stream  # or your own compatible wrapper

config = Config()
logger = CustomLogger()
recorder = Recording(config, logger)
vad = SileroVAD(config=config, logger=logger)

communication = Stream(config)
communication.start_stream()

wav_bytes = recorder(communication, vad)
communication.audio_terminate()

# Optionally persist to disk
if wav_bytes:
    with open('./recorder/recording.wav', 'wb') as f:
        f.write(wav_bytes)
```

If you already use the full application flow (`app.py`), the `Recording` instance is created and invoked internally during the wake scenario.
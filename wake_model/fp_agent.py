from datetime import datetime
import torch
import dataclasses
import pyaudio
import scipy.io.wavfile as wavfile
from collections import deque
from model import get_proba

FORMAT = pyaudio.paFloat32
CHANNELS = 1
RATE = 16000
CHUNK = 1280 #16000
BUFFER_SIZE = 13
THRESHOLD = .5


audio = pyaudio.PyAudio()
stream = audio.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

print("Recording...")

buffer = deque(maxlen=BUFFER_SIZE)
while True:
    data = stream.read(CHUNK)
    chunk = torch.frombuffer(data, dtype=torch.float32)
    buffer.append(chunk)
    if len(buffer) < BUFFER_SIZE:
        continue
    waveform = torch.concatenate(tuple(buffer))
    prob_true = get_proba(waveform)
    print(f'Probability of AkylAi: {prob_true}')
    if prob_true >= THRESHOLD:
        current_time = datetime.now()
        wavfile.write(f'./FP_audio/{current_time}.wav', RATE, waveform.numpy())
        buffer.clear()
        print('!!!_____file saved_____!!!')






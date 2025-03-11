import pyaudio
import numpy as np
import subprocess
import torch
import torchaudio
from scipy.io.wavfile import write
from WiFi_connect_sound_config.utils import int16_to_float32, decoder
import time

click = ['aplay', '/root/milo/wavs/click.wav']

def listen_WiFi()->str:

    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000
    CHUNK = 1280
    DURATION = 10
    threshold = 5
    count_pass_chunk = 4

    mel_spectrogram = torchaudio.transforms.MelSpectrogram(
        sample_rate=RATE,
        n_fft=512,
        hop_length=128,
        n_mels=128,
        f_min=1000.0,
        f_max=7500.0
    )
    subprocess.run(click, check=True)
    time.sleep(1)
    audio = pyaudio.PyAudio()
    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        frames_per_buffer=CHUNK)

    stop_critery = 0
    start_rec = False
    pass_chunk = 0
    frames = []

    while stop_critery <= RATE*DURATION/CHUNK:
        data = stream.read(CHUNK)
        if pass_chunk < count_pass_chunk:
            pass_chunk += 1
            print('!__PassChunk__!')
            continue
        if not start_rec:
            print("Recording...") 
            array = torch.frombuffer(data, dtype=torch.int16)
            signal = int16_to_float32(array)
            mel_spec = mel_spectrogram(signal).squeeze().numpy()**.5
            for col in mel_spec[-5]:
                if col > threshold:
                    start_rec = True
                    print('___Found Start___')
                    break
        if start_rec:
            print('start_rec')
            stop_critery += 1
            frames.append(np.frombuffer(data, dtype=np.int16))

    print(f'LENDHT OF FMAMES LIST IS {len(frames)}')
    print("Finished recording.")
    stream.stop_stream()
    stream.close()
    audio.terminate()


    text_result = decoder(np.array(frames).ravel()[int(RATE/1.5):], threshold)
    print(text_result)
    return text_result

# listen_WiFi()

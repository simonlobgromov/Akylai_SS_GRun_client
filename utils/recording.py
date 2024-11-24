import wave
import time
import sys

import pyaudio
import numpy as np

#Record what user say


CHUNK = 1024
FORMAT = pyaudio.paInt32
CHANNELS = 1 
RATE = 44100
RECORD_SECONDS = 5

def recording():
    with wave.open(f"sending.wav", 'wb') as wf:
        p = pyaudio.PyAudio()
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(p.get_sample_size(FORMAT))
        wf.setframerate(RATE)

        stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True)

        print('Recording...')
        for _ in range(0, RATE // CHUNK * RECORD_SECONDS):
            wf.writeframes(stream.read(CHUNK))
        print('Done')
        
        
        stream.close()
        p.terminate()
        
   
if __name__ == '__main__':
    recording()
    
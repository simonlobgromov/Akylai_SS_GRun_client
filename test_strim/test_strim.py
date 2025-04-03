import torch
import pyaudio
import wave
from scipy.io.wavfile import read
import scipy.io.wavfile as wavfile


class Stream:

    def __init__(self)->None:
        
        self.audio = pyaudio.PyAudio()
        self.FORMAT = pyaudio.paInt16 #Float32
        self.CHANNELS = 1
        self.RATE = 48000
        self.CHUNK = 1280
        self.stream = None

    def start_stream(self)->None:
        self.stream = self.audio.open(format=self.FORMAT,
                                    channels=self.CHANNELS,
                                    rate=self.RATE,
                                    input=True,
                                    output=True,
                                    frames_per_buffer=self.CHUNK)

    def stop_stream(self)->None:
        self.stream.stop_stream()
        self.stream.close()
        self.stream = None

    def audio_terminate(self)->None:
        self.stream.stop_stream()
        self.stream.close()
        self.stream = None
        self.audio.terminate()


wf = wave.open('./test_audio.wav', 'rb')



def main()->None:

    communication = Stream()
    communication.start_stream()
    sound_ = wf.readframes(1280)
    input_audio = []
    for _ in range(200):
        print('chunk')
        data = communication.stream.read(1280, exception_on_overflow=False)
        chunk = torch.frombuffer(data, dtype=torch.int16)
        communication.stream.write(sound_)
        sound_ = wf.readframes(1280)
        input_audio.append(chunk)
    input_audio = torch.cat(input_audio)
    wavfile.write('input_audio.wav', 48000, input_audio.numpy())

if __name__ == "__main__":
    try:
        main()
    except ValueError as e:
        pass
    except KeyboardInterrupt:
        print('Fuck youself!')
    except Exception as e:
        pass
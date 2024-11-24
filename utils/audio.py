import wave
import time
import sys

import pyaudio
import numpy as np


class Audio_in_out:
    
    
    def __init__(self):
        self.pyi = pyaudio.PyAudio()

        # Open stream using callback (3)
        self.stream = self.pyi.open(format=pyaudio.paInt32,
                        channels=1,
                        rate=44100,
                        input=True,
                        output=True)



    def play_greetings(self): 
        with wave.open("./greetings2.wav", 'rb') as wf:
            self.stream.start_stream()
            # read data (based on the chunk size)
            data = wf.readframes(1024)

            # play stream (looping from beginning of file to the end)
            while data:
                # writing to the stream is what *actually* plays the sound.
                self.stream.write(data)
                data = wf.readframes(1024)


            self.stream.stop_stream()
            # self.stream.close()

        # Release PortAudio system resources (6)
        # self.pyi.terminate()
        
    def recording(self):
        
        with wave.open(f"./sending.wav", 'wb') as wf:
            self.stream.start_stream()
            wf.setnchannels(1)
            wf.setsampwidth(pyaudio.paInt32)
            wf.setframerate(44100)
            
            
            print('Recording...')
            for _ in range(0, 44100 // 1024 * 5):
                wf.writeframes(self.stream.read(1024))
            print('Done')
            self.stream.stop_stream()
            
            # self.stream.close()
            # self.pyi.terminate()
            
    def play_answer(self): 
        with wave.open("./output.wav", 'rb') as wf:
            self.stream.start_stream()
            # read data (based on the chunk size)
            data = wf.readframes(1024)

            # play stream (looping from beginning of file to the end)
            while data:
                # writing to the stream is what *actually* plays the sound.
                self.stream.write(data)
                data = wf.readframes(1024)


            self.stream.stop_stream()
            # self.stream.close()

        # Release PortAudio system resources (6)
        # self.pyi.terminate()
        
        
        
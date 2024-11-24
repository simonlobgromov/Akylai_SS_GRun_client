import wave
import time
import sys

import pyaudio
import numpy as np

# if len(sys.argv) < 2:
#     print(f'Plays a wave file. Usage: {sys.argv[0]} filename.wav')
#     sys.exit(-1)

#play greetings
def play_greetings():
    with wave.open("/root/akylai/oy.wav", 'rb') as wf:
        

        # Instantiate PyAudio and initialize PortAudio system resources (2)
        p = pyaudio.PyAudio()

        # Open stream using callback (3)
        stream = p.open(format=pyaudio.paInt32,
                        channels=1,
                        rate=44100,
                        input=False,
                        output=True)

       # read data (based on the chunk size)
        data = wf.readframes(1024)

        # play stream (looping from beginning of file to the end)
        while data:
            # writing to the stream is what *actually* plays the sound.
            stream.write(data)
            data = wf.readframes(1024)



        stream.close()

    # Release PortAudio system resources (6)
    p.terminate()
    
    
    
def play_answer():
    with wave.open("./output.wav", 'rb') as wf:
        

        # Instantiate PyAudio and initialize PortAudio system resources (2)
        p = pyaudio.PyAudio()

        # Open stream using callback (3)
        stream = p.open(format=pyaudio.paInt32,
                        channels=1,
                        rate=44100,
                        input=False,
                        output=True)

       # read data (based on the chunk size)
        data = wf.readframes(1024)

        # play stream (looping from beginning of file to the end)
        while data:
            # writing to the stream is what *actually* plays the sound.
            stream.write(data)
            data = wf.readframes(1024)



        stream.close()

    # Release PortAudio system resources (6)
    p.terminate()



if __name__ == '__main__': 
    play_greetings()
    

    
    
    
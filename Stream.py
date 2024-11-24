import pyaudio
from typing import Tuple , Callable
import numpy as np
import wave
# from eff_word_net.engine import HotwordDetector
# from eff_word_net import RATE

NoParameterFunction = Callable[[],None]
AudioFrameFunction = Callable[[],np.array]


class CustomAudioStream :
    """
    CustomAudioStream implementation allows developers to use 
    any 16000Hz sampled audio streams with inference engine

    It tries to add sliding window to audio streams
    """
    def __init__(
        self,
        open_stream:Callable[[],None],
        close_stream:Callable[[],None],
        get_next_frame:Callable[[],np.array],
        window_length_secs: int = 1,
        sliding_window_secs: float = 1/8
        ):

        self._open_stream = open_stream
        self._close_stream = close_stream
        self._get_next_frame = get_next_frame
        self._window_size = 9702#int(window_length_secs * 16000)
        self._sliding_window_size = int(sliding_window_secs * 44100)

        self._out_audio = np.zeros(self._window_size) #blank 1 sec audio
        print("Initial S",self._out_audio.shape)

    def start_stream(self):
        self._out_audio = np.zeros(self._window_size)
        self._open_stream()
        for i in range(44100//self._sliding_window_size -1):
            self.getFrame()

    def close_stream(self):
        self._close_stream()
        self._out_audio = np.zeros(self._window_size)

    def getFrame(self):
        new_frame = self._get_next_frame()
        
        # print(new_frame.shape)

        #print("Prior:", self._out_audio.shape, new_frame.shape )
        assert new_frame.shape == (self._sliding_window_size,), \
            "audio frame size from src doesnt match sliding_window_secs"


        self._out_audio = np.append(
                self._out_audio[self._sliding_window_size:],
            new_frame 
        )

        #print(self._out_audio.shape)

        return self._out_audio

class SimpleMicStream(CustomAudioStream) :

    """
    Implements mic stream with sliding window, 
    implemented by inheriting CustomAudioStream
    """
    def __init__(self,window_length_secs=1, 
                 sliding_window_secs: float =1/8):
        self.py=pyaudio.PyAudio()

        CHUNK = int(sliding_window_secs*44100)
        print("Chunk size", CHUNK)
        
        self.mic_stream=self.py.open(
            format=pyaudio.paInt32,
            channels=1,
            rate=44100,
            input=True,
            output=True,
            frames_per_buffer=CHUNK
        )

        self.mic_stream.stop_stream()

        CustomAudioStream.__init__(
            self,
            open_stream = self.mic_stream.start_stream,
            close_stream = self.mic_stream.stop_stream,
            get_next_frame = lambda : (
                np.frombuffer(self.mic_stream.read(CHUNK,exception_on_overflow = False),dtype=np.int32) 
                ),
                window_length_secs=window_length_secs,
                sliding_window_secs=sliding_window_secs
        )

    
    
    def play_greetings(self): 
        with wave.open("./greetings3.wav", 'rb') as wf:
            self.mic_stream.start_stream()
            # read data (based on the chunk size)
            data = wf.readframes(1024)

            # play stream (looping from beginning of file to the end)
            while data:
                # writing to the stream is what *actually* plays the sound.
                self.mic_stream.write(data)
                data = wf.readframes(1024)


            self.mic_stream.stop_stream()
            # self.stream.close()

        # Release PortAudio system resources (6)
        # self.pyi.terminate()
        
    def recording(self):
        
        with wave.open(f"./sending.wav", 'wb') as wfile:
            
            self.mic_stream.start_stream()
            wfile.setnchannels(1)
            wfile.setsampwidth(self.py.get_sample_size(pyaudio.paInt32))
            wfile.setframerate(44100)
            
            
            print('Recording...')
            for _ in range(0, 44100 // 1024 * 5):
                wfile.writeframes(self.mic_stream.read(1024))
            print('Done')
            self.mic_stream.stop_stream()
            
            # self.stream.close()
            # self.pyi.terminate()
            
    def play_answer(self): 
        with wave.open("./output.wav", 'rb') as wf:
            self.mic_stream.start_stream()
            # read data (based on the chunk size)
            data = wf.readframes(1024)

            # play stream (looping from beginning of file to the end)
            while data:
                # writing to the stream is what *actually* plays the sound.
                self.mic_stream.write(data)
                data = wf.readframes(1024)


            self.mic_stream.stop_stream()
            # self.stream.close()

        # Release PortAudio system resources (6)
        # self.pyi.terminate()


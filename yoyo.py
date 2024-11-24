import numpy as np
import pyaudio
import threading
import scipy.io.wavfile as wavfile
import time
import wave
import requests
import subprocess
from gradio_client import Client, file
from scipy.signal import resample
from settings_info_device.about_me import get_json_info
from settings_info_device.make_settings import MakeSettings

def resample_wav(input_file, output_file, new_sample_rate):
    """
    Resample a WAV file to a new sample rate.

    Args:
        input_file (str): Path to the input WAV file.
        output_file (str): Path to the output WAV file.
        new_sample_rate (int): New sample rate (e.g., 44 kHz).

    Returns:
        None
    """
    sample_rate, data = wavfile.read(input_file)

    new_data = resample(data, int(new_sample_rate / sample_rate * len(data)))
    wavfile.write(output_file, new_sample_rate, (new_data*32768).astype(np.int32))





HF_TOKEN = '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'
client = Client("the-cramer-project/AkylAI_assistant", hf_token=HF_TOKEN)


def play_answer(stream, filename):
    with wave.open(filename, 'rb') as wf:
        stream.start_stream()
       # read data (based on the chunk size)
        data = wf.readframes(1024)

        # play stream (looping from beginning of file to the end)
        while data:
            # writing to the stream is what *actually* plays the sound.
            stream.write(data)
            data = wf.readframes(1024)
            
        stream.stop_stream()


def send_file(filename):
    # Replace 'your_filename.wav' with the actual filename of your audio file
    # filename = '/root/akylai/sending.wav'

    result = client.predict(
        audio_path=file('/root/akylai/streams/recording.wav'),
        speaking_rate=0.8,
        json_input=file('./settings_info_device/device_info.json'),
        api_name="/process_audio"
    )
    print(result)

    return result
        


FORMAT = pyaudio.paInt32
CHANNELS = 1
SAMPLE_RATE = 44100
CHUNK = 1024

audio = pyaudio.PyAudio()
recording = False

def stop():
    global recording
    while True:
        input("Press Enter to toggle recording: ")
        recording = not recording

def start_recording():
    stream = audio.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=SAMPLE_RATE,
                        input=True,
                        output=True,
                        frames_per_buffer=CHUNK)
    
    stop_listener = threading.Thread(target=stop)
    stop_listener.daemon = True
    stop_listener.start()

    user_recording = []

    ou = True

    while True:
        if recording:
            print("Recording")
            if (stream.is_stopped()):
                stream.start_stream()
            if (ou):
                get_json_info()
                print('Creating json!!!')
                with wave.open("./streams/oy.wav", 'rb') as wf:
                    # read data (based on the chunk size)
                    data = wf.readframes(1024)

                    # play stream (looping from beginning of file to the end)
                    while data:
                        # writing to the stream is what *actually* plays the sound.
                        stream.write(data)
                        data = wf.readframes(1024)


                    stream.stop_stream()

                stream.start_stream()
            ou = False
            audio_chunk = stream.read(CHUNK, exception_on_overflow=False)
            audio_int32 = np.frombuffer(audio_chunk, np.int32)
            user_recording.append(audio_int32)
        else:
            if user_recording:
                print("Saving")
                audio_array = np.concatenate(user_recording).astype(np.int32)
                wavfile.write('./streams/recording.wav', SAMPLE_RATE, audio_array)
                user_recording = []  # Clear the recording buffer after saving

                print("Sending")
                audio_path, setting_config = send_file("./streams/recording.wav")
                print(setting_config)
                make_settings = MakeSettings(setting_config)
                make_settings()

                print("Playing")
                resample_wav(audio_path, './resampled.wav', 44100)
                play_answer(stream, './resampled.wav')



                ou = True
                time.sleep(3)
            else:
                time.sleep(0.2)
                print("Next iteration")             

try:
    start_recording()
except KeyboardInterrupt:
    print("Recording stopped")
finally:
    audio.terminate()
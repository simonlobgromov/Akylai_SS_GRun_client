import numpy as np
import pyaudio
import threading
import scipy.io.wavfile as wavfile
import time
import wave
import requests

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

    # Open the audio file in binary mode
    with open(filename, 'rb') as f:
        audio_data = f.read()

        # Set the URL of your Cloud Run endpoint
        url = "https://white-7uxkwcnzva-uc.a.run.app/upload/"

        # Prepare the data to be sent
        files = {'audio': (filename, audio_data, 'audio/wav')}

        # Send the POST request using requests library
        response = requests.post(url, files=files)

        # Check for successful upload (consider adding error handling)
        if response.status_code == 200:
        # Save the response content (assuming it's the processed audio)
    
            with open("output.wav", 'wb') as f:
                f.write(response.content)
                print("Audio uploaded and response saved successfully!")
        else:
            print(f"Error uploading audio: {response.status_code}")
        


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
                send_file("./streams/recording.wav")

                print("Playing")

                play_answer(stream, "./output.wav")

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
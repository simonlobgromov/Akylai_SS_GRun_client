import numpy as np
import wave
import torch
import cv2
import torchaudio
torchaudio.set_audio_backend("soundfile")
import pyaudio
import threading
import scipy.io.wavfile as wavfile
from gradio_client import Client, file

from utils.cloud_coonect import send_file
from gif import animate

import time


resampler = torchaudio.transforms.Resample(44100, 16_000)
client = Client("the-cramer-project/Wave2Vec_Kyrgyz")

# model, utils = torch.hub.load(repo_or_dir='snakers4/silero-vad',
#                               model='silero_vad',
#                               force_reload=True)

def init_jit_model(model_path: str,
                   device=torch.device('cpu')):
    torch.set_grad_enabled(False)
    model = torch.jit.load(model_path, map_location=device)
    model.eval()
    return model


model = init_jit_model("./silero_vad.jit")

#play greetings
def play_greetings(stream):
    with wave.open("/root/akylai/oy.wav", 'rb') as wf:
        stream.start_stream()
         # read data (based on the chunk size)
        data = wf.readframes(1024)

        # play stream (looping from beginning of file to the end)
        while data:
            # writing to the stream is what *actually* plays the sound.
            stream.write(data)
            data = wf.readframes(1024)

        stream.stop_stream()
    
    
def play_answer(stream):
    with wave.open("/root/akylai/output.wav", 'rb') as wf:
        stream.start_stream()
       # read data (based on the chunk size)
        data = wf.readframes(1024)

        # play stream (looping from beginning of file to the end)
        while data:
            # writing to the stream is what *actually* plays the sound.
            stream.write(data)
            data = wf.readframes(1024)
            
        stream.stop_stream()



# Provided by Alexander Veysov
def int2float(sound):
    abs_max = np.abs(sound).max()
    sound = sound.astype('float32')
    if abs_max > 0:
        sound *= 1/32768
    sound = sound.squeeze()  # depends on the use case
    return sound


FORMAT = pyaudio.paInt32
CHANNELS = 1
SAMPLE_RATE = 44100
CHUNK = 9072

audio = pyaudio.PyAudio()

num_samples = 9072

def stop():
    input("Press Enter to stop the recording:")
    global continue_recording
    continue_recording = False

def float_zero_dist(arr:np.ndarray):
  return ((arr-arr.mean())/arr.std()).astype(np.float32)


def start_recording():
    
    stream = audio.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=SAMPLE_RATE,
                    input=True,
                    output=True,
                    frames_per_buffer=CHUNK)
    
    
    
    
    
    
    global continue_recording
    continue_recording = True
        
    # stop_listener = threading.Thread(target=stop)
    # stop_listener.start()

    is_probably_akylai = []

    user_recording = []

    record_from_user = False

    while continue_recording:
        
        # frames = []
        # for _ in range(11): 
        #     frames.append(stream.read(CHUNK))
        audio_chunk = stream.read(num_samples, exception_on_overflow=False)
    
        # in case you want to save the audio later
        
        audio_int32 = np.frombuffer(audio_chunk, np.int32)

        # audio_float32 = librosa.resample(float_zero_dist(audio_int32), orig_sr=44100, target_sr=16000)
        # audio_float32 = int2float(audio_int16)
        tensor_audio_float32 = torch.from_numpy(int2float(audio_int32))
        tensor_audio_float32 = resampler(tensor_audio_float32)

        # get the confidences and add them to the list to plot them later
        new_confidence = model(tensor_audio_float32, 16000).item()
        print(new_confidence)

        if (record_from_user):
            if (new_confidence > 0.7):
                user_recording.append(audio_int32)
                continue
            # if (new_confidence < 0.5 and len(user_recording) == 0):
            #     continue

            if (new_confidence < 0.7 and len(user_recording) > 0):
                print("user recording ", len(user_recording))
                print(new_confidence)
                
                stream.stop_stream()
                audio_thread = threading.Thread(target=play_answer, args=(stream,))
    
                
                audio_array = np.concatenate(user_recording).astype(np.int32)

                wavfile.write('/root/akylai/sending.wav', 44100, audio_array)
                
                
                
                send_file()
                time.sleep(.2)
                
                # for animations in windows
                cv2.namedWindow("GIF Animation", cv2.WND_PROP_FULLSCREEN)
                cv2.setWindowProperty("GIF Animation", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

                audio_thread.start()
                
                
                animate(audio_thread)
                # play_answer(stream=stream)
                
                # close thread
                audio_thread.join()
                #close animation
                cv2.destroyAllWindows()
                
                user_recording = [] 
                record_from_user = False
                stream.start_stream()
        else:
            if (new_confidence > 0.7 and not record_from_user):
                is_probably_akylai.append(audio_int32)
                continue

            if (len(is_probably_akylai) > 0):
                stream.stop_stream()
                audio_array = np.concatenate(is_probably_akylai).astype(np.int32)

                wavfile.write('/root/akylai/tt.wav', 44100, audio_array)
                is_probably_akylai = []

                result = client.predict(
                    file_=file('/root/akylai/tt.wav'),
                    api_name="/predict"
                )

                print("Stt:", result)

                if "ай" in result.lower().replace(" ", ""):
                    print('Greetings')
                    # Akylai should say "Ou uguvatam"
                    # print("Салам, брат!")
                    play_greetings(stream=stream)
                    record_from_user = True
                    time.sleep(0.1)
                
                stream.start_stream()
                    
        


if __name__ == '__main__': 
    start_recording()

import torch 
import torchaudio
import numpy as np
import librosa


import scipy.io.wavfile as wavfile
from gradio_client import Client, file

from time import sleep



from Stream import SimpleMicStream
from WakeRNN import WakeRNN
# from utils.audio import Audio_in_out
from utils.cloud_coonect import send_file
# from utils.play_greetings import play_greetings, play_answer
from utils.recording import recording


# audio  = Audio_in_out()

mic_stream = SimpleMicStream(
    window_length_secs=.250,
    sliding_window_secs=.22
)
model, _ = torch.hub.load(repo_or_dir='snakers4/silero-vad',
                              model='silero_vad',
                              force_reload=True)

model.eval()

resampler = torchaudio.transforms.Resample(441000, 16_000)

client = Client("the-cramer-project/Wave2Vec_Kyrgyz")


def float_zero_dist(arr: np.ndarray):
  return ((arr-arr.mean())/arr.std()).astype(np.float32)

def int2float(sound):
    abs_max = np.abs(sound).max()
    sound = sound.astype('float32')
    if abs_max > 0:
        sound *= 1/32768
    sound = sound.squeeze()  # depends on the use case
    return sound



# model = WakeRNN()
# model.load_state_dict(torch.load("./hotworddetector.pth"))
# h = model.init_hidden(1)

is_probably_akylai = []

user_recording = []

record_from_user = False



while True :
    mic_stream.start_stream()
    
    frame = mic_stream.getFrame()
    
    # audio_int32 = np.frombuffer(audio_chunk, np.int32)

    # audio_float32 = librosa.resample(float_zero_dist(frame), orig_sr=44100, target_sr=16000)
    audio_float32 = int2float(frame)
    audio_float32 = torch.from_numpy(audio_float32).view(1, -1)
    audio_float32 = resampler(audio_float32)
    
    # get the confidences and add them to the list to plot them later
    with torch.no_grad():
        new_confidence = model(audio_float32, 16000).item()
        print(new_confidence)
    
    # frame = int2float(frame)
    
    # with torch.no_grad():
    #     # model.eval()
        
    #     frame = torch.from_numpy(frame).view(1, -1)
    #     # print(resampler(frame))
    #     volumeter = model(resampler(frame), 16000).item()
    #     print(volumeter)
        if (record_from_user):
            if (new_confidence > 0.9):
                user_recording.append(frame)
                continue

            if (new_confidence < 0.6 and len(user_recording) > 0):
                mic_stream.close_stream()
                
                audio_array = np.concatenate(user_recording).astype(np.int32)

                wavfile.write('./streams/sending.wav', 44100, audio_array)
                # Call to our stt-tts server
                send_file()
                sleep(.2)
                mic_stream.play_answer()
                record_from_user = False
                mic_stream.start_stream()
        else:
            if (new_confidence > 0.90 and not record_from_user):
                is_probably_akylai.append(frame)
                continue

            if (len(is_probably_akylai) > 0):
                mic_stream.close_stream()
                audio_array = np.concatenate(is_probably_akylai).astype(np.int32)

                wavfile.write('./tt.wav', 44100, audio_array)
                is_probably_akylai = []

                result = client.predict(
                    file_=file('./tt.wav'),
                    api_name="/predict"
                )

                print("Stt:", result)

                if "кылай" in result.lower().replace(" ", ""):
                    # Akylai should say "Ou uguvatam"
                    # print("Салам, брат!")
                    mic_stream.play_greetings()
                    record_from_user = True
                    sleep(.2)
                
                mic_stream.start_stream()
        
            
           
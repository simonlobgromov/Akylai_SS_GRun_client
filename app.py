import torch
import pyaudio
from scipy.io.wavfile import read
from collections import deque
from wake_model.model import get_proba
from VAD_model.vad import speech_detection
from recorder.record import Recording
from animation.gif import animate
import threading
import subprocess
from gradio_client import Client, file
from settings_info_device.about_me import get_json_info
from settings_info_device.make_settings import MakeSettings
from config import Config
import time


HF_TOKEN = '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'
client = Client("the-cramer-project/AkylAI_assistant", hf_token=HF_TOKEN)
config = Config()
get_rec = Recording(config)

def click()->None:
    command = ["aplay", './service_sounds/click.wav']
    try:
        result = subprocess.run(command, check=True, text=True, capture_output=True)
        print("Play:", result.stdout)
    except subprocess.CalledProcessError as e:
        print("Fucking ERROR:", e.stderr)

def send_file()->tuple:

    result = client.predict(
        audio_path=file(config.REC_PATH),
        speaking_rate=0.8,
        json_input=file('./settings_info_device/device_info.json'),
        api_name="/process_audio"
    )
    return result

def scenario(communication):
    # sample_rate, data = read("./service_sounds/click.wav")
    # communication.stop_stream()
    # communication.start_stream(True)

    # for i in range(0, len(data), communication.CHUNK):
    #     communication.stream.write(data[i:i + communication.CHUNK].tobytes())
    
    # communication.stop_stream()
    # communication.start_stream()
    
    animation_thread = threading.Thread(target=animate, args=(threading.current_thread(),))
    device_info_thread = threading.Thread(target=get_json_info)
    animation_thread.start()
    device_info_thread.start()

    get_rec(communication, speech_detection)
    communication.audio_terminate()

    device_info_thread.join()
    print('sending')
    audio_path, setting_config = send_file()
    print(setting_config)
    make_settings = MakeSettings(setting_config)
    make_settings()

    command = ["aplay", audio_path]
    try:
        result = subprocess.run(command, check=True, text=True, capture_output=True)
        print("Play:", result.stdout)
    except subprocess.CalledProcessError as e:
        print("Fucking ERROR:", e.stderr)


class Stream:

    def __init__(self, config)->None:
        
        self.audio = pyaudio.PyAudio()
        self.FORMAT = config.FORMAT
        self.CHANNELS = config.CHANNELS
        self.RATE = config.RATE
        self.CHUNK = config.CHUNK
        self.stream = None

    def start_stream(self, output:bool=False)->None:
        input_, output_ = (False, True) if output else (True, False)
        self.stream = self.audio.open(format=self.FORMAT,
                                    channels=self.CHANNELS,
                                    rate=self.RATE,
                                    input=input_,
                                    output=output_,
                                    frames_per_buffer=self.CHUNK)

    def stop_stream(self)->None:
        print("Finished recording.")
        self.stream.stop_stream()
        self.stream.close()

    def audio_terminate(self)->None:
        self.stream.stop_stream()
        self.stream.close()
        self.audio.terminate()


click()
time.sleep(1)

communication = Stream(config)
buffer = deque(maxlen=config.BUFFER_SIZE)
speech_detected_counter = 0
communication.start_stream()

while True:
    data = communication.stream.read(config.CHUNK, exception_on_overflow=False)
    chunk = torch.frombuffer(data, dtype=torch.float32)
    buffer.append(chunk)

    if len(buffer) < config.BUFFER_SIZE:
        continue

    waveform = torch.cat(tuple(buffer))

    if speech_detection(chunk) > config.THRESHOLD_VAD or speech_detected_counter > 0:
        if speech_detected_counter == 0:
            speech_detected_counter = config.HOLD_COUNT

        prob_true = get_proba(waveform)
        print(f'Probability of AkylAi: {prob_true}')

        if prob_true >= config.THRESHOLD_WW:
            print('#_______ OY! _______#')
            scenario(communication)
            break
    else:
        print('NO SPEECH')

    if speech_detected_counter > 0:
        speech_detected_counter -= 1

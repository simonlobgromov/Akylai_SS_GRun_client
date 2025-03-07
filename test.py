import torch
import pyaudio
from scipy.io.wavfile import read
from collections import deque
from wake_model.model import get_proba
from VAD_model.vad import SileroVAD  # speech_detection
from recorder.record import Recording
from config import Config
from castom_logger import CustomLogger
import requests
import json # only demo


config = Config()
logger = CustomLogger('test.log')
get_rec = Recording(config, logger)
vad = SileroVAD(config=config, logger=logger)


def scenario(communication):
    with open('./settings_info_device/device_info.json', 'r') as file: # only demo
        settings_conf = json.load(file)

    binary_audio = get_rec(communication, vad)
    if binary_audio:
        
        server_url = "http://0.0.0.0:8000/process_audio/"
        files = {'audio': ('audio.wav', binary_audio, 'audio/wav')}
        headers = {'X-Device-Config': json.dumps(settings_conf)}
        
        try:
            response = requests.post(server_url, files=files, headers=headers)
            
            if response.status_code == 200:
                response_audio = response.content
                updated_settings = json.loads(response.headers.get('X-Settings', '{}'))
                print(f'Updated settings: {updated_settings}')
                print(f'Response audio: {response_audio}')
                
            else:
                print(f"ERROR: {response.status_code}, {response.text}")
        
        except Exception as e:
            print(f"Request error: {e}")

    communication.audio_terminate()


class Stream:

    def __init__(self, config)->None:
        
        self.audio = pyaudio.PyAudio()
        self.FORMAT = config.FORMAT
        self.CHANNELS = config.CHANNELS
        self.RATE = config.RATE
        self.CHUNK = config.CHUNK
        self.stream = None

    def start_stream(self, output:bool=False)->None:
        logger.info('Start stream')
        input_, output_ = (False, True) if output else (True, False)
        self.stream = self.audio.open(format=self.FORMAT,
                                    channels=self.CHANNELS,
                                    rate=self.RATE,
                                    input=input_,
                                    output=output_,
                                    frames_per_buffer=self.CHUNK)

    def stop_stream(self)->None:
        logger.info('Stop stream')
        self.stream.stop_stream()
        self.stream.close()
        self.stream = None

    def audio_terminate(self)->None:
        logger.info('Audio terminate')
        self.stream.stop_stream()
        self.stream.close()
        self.stream = None
        self.audio.terminate()


def main()->None:

    communication = Stream(config)
    buffer = deque(maxlen=config.WW_BUFFER_SIZE)
    speech_detected_counter = 0
    communication.start_stream()
    num_iter_reset_vad = config.NUM_ITER_RESET_VAD


    logger.info('START LISTENING')
    while True:
        data = communication.stream.read(config.CHUNK, exception_on_overflow=False)
        chunk = torch.frombuffer(data, dtype=torch.float32)
        buffer.append(chunk)

        if len(buffer) < config.WW_BUFFER_SIZE:
            continue

        waveform = torch.cat(tuple(buffer))
        vad_prob = vad.process_chunk(chunk) # speech_detection(chunk)

        if vad_prob > config.THRESHOLD_VAD or speech_detected_counter > 0:
            num_iter_reset_vad = config.NUM_ITER_RESET_VAD
            if speech_detected_counter == 0:
                speech_detected_counter = config.HOLD_COUNT

            prob_true = get_proba(waveform)
            print(f'Probability of AkylAi: {prob_true}')

            if prob_true >= config.THRESHOLD_WW:

                logger.info(f'__OY__! WW_prob: {prob_true}, VAD_prob: {vad_prob}')
                scenario(communication)
                break
        else:
            print('NO SPEECH')
            if num_iter_reset_vad < 0:
                num_iter_reset_vad = config.NUM_ITER_RESET_VAD
                vad.reset_states()
            else:
                num_iter_reset_vad -= 1

        if speech_detected_counter > 0:
            speech_detected_counter -= 1




if __name__ == "__main__":
    while True:
        try:
            main()
        except ValueError as e:
            logger.error(f"Handled ValueError: {e}")
        except KeyboardInterrupt:
            logger.info("Exiting program...")
            break
        except Exception as e:
            logger.critical(f"An unexpected error occurred: {e}")
            break

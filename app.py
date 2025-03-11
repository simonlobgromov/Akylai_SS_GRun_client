import torch
import pyaudio
from scipy.io.wavfile import read
from collections import deque
from wake_model.model import get_proba
from VAD_model.vad import SileroVAD
from recorder.record import Recording
from animation.gif import Animate
import threading
import subprocess
from settings_info_device.about_me import DeviceInfo
from settings_info_device.make_settings import MakeSettings
from service_sounds.play_sound import SystemSound
from config import Config
from castom_logger import CustomLogger
import tempfile
import os
import requests
import json
# WiFi
from WiFi_connect_sound_config.check_wifi_script import check_wifi_connection
from WiFi_connect_sound_config.config_listener import WiFiListener


config = Config()
logger = CustomLogger()
get_rec = Recording(config, logger)
vad = SileroVAD(config=config, logger=logger)
animate = Animate()
device_info = DeviceInfo()
system_sound = SystemSound(config, logger)



def send_file(binary_audio:bytes, device_info:dict)->tuple:

    logger.info('Start send_file()')
    animate.set_task('sending')
             
    files = {'audio': ('audio.wav', binary_audio, 'audio/wav')}
    headers = {'X-Device-Config': json.dumps(device_info)}
    
    try:
        response = requests.post(config.SERVER_URL, files=files, headers=headers)
        
        if response.status_code == 200:
            response_audio = response.content
            setting_config = json.loads(response.headers.get('X-Settings', '{}'))

            # with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            #     temp_file.write(response_audio)
            #     temp_file_path = temp_file.name
            response_audio_path = './responce_audio/response_audio.wav'
            with open(response_audio_path, 'wb') as f:
                f.write(response_audio)

            logger.info('End send_file(). File ressived')
            return response_audio_path, setting_config
        else:
            logger.error(f"ERROR: {response.status_code}, {response.text}")
            raise Exception(f"Server error: {response.status_code}")
    
    except Exception as e:
        logger.error(f"Request error: {e}")
        raise


def scenario(communication):

    if check_wifi_connection():
        animate.set_task('recording')
        animation_thread = threading.Thread(target=animate.play_gif, args=(threading.current_thread(),))
        device_info_thread = threading.Thread(target=device_info.get_info)
        animation_thread.start()
        device_info_thread.start()

        binary_audio = get_rec(communication, vad)
        communication.audio_terminate()

        device_info_thread.join()

        if binary_audio:
            try:
                audio_path, setting_config = send_file(binary_audio, device_info.info)
                make_settings = MakeSettings(setting_config)
                make_settings()

                command = ["aplay", audio_path]
                try:
                    animate.set_task('play_answer')
                    logger.info('Start PLAY')
                    result = subprocess.run(command, check=True, text=True, capture_output=True)
                    # os.unlink(audio_path)
                except subprocess.CalledProcessError as e:
                    logger.error(f"PLAY ERROR: {str(e.stderr)}")
            except Exception as e:
                system_sound.play_system_sound('no_server_connect')
                logger.error(f"Failed to process server response: {e}")
        
        animate.set_task('terminate_session')

    else:
        communication.audio_terminate()
        wifi_listener = WiFiListener(logger, system_sound)
        wifi_listener()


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
        vad_prob = vad.process_chunk(chunk)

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
    if check_wifi_connection():
        system_sound.play_system_sound('click')
        logger.info('WiFi is on point!')
    else:
        system_sound.play_system_sound('no_wifi')
        logger.info('WiFi is not on point!')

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

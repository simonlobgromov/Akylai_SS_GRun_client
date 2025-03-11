import pyaudio
import numpy as np
import subprocess
import torch
import torchaudio
from scipy.io.wavfile import write
from WiFi_connect_sound_config.utils import int16_to_float32, decoder
import time


class WiFiListener:
    def __init__(self, logger, system_sound):

        self.wpa_supplicant_conf_path = '../../etc/wpa_supplicant.conf'
        self.FORMAT = pyaudio.paInt16
        self.CHANNELS = 1
        self.RATE = 16000
        self.CHUNK = 1280
        self.DURATION = 10
        self.threshold = 5
        self.count_pass_chunk = 4
        self.logger = logger
        self.system_sound = system_sound
        self.mel_spectrogram = torchaudio.transforms.MelSpectrogram(
                                                                    sample_rate=self.RATE,
                                                                    n_fft=512,
                                                                    hop_length=128,
                                                                    n_mels=128,
                                                                    f_min=1000.0,
                                                                    f_max=7500.0
                                                                    )

    def listen_WiFi(self)->str:

        self.system_sound.play_system_sound('click')
        time.sleep(1)

        audio = pyaudio.PyAudio()
        stream = audio.open(format=self.FORMAT,
                            channels=self.CHANNELS,
                            rate=self.RATE,
                            input=True,
                            frames_per_buffer=self.CHUNK)

        stop_critery = 0
        start_rec = False
        pass_chunk = 0
        frames = []

        while stop_critery <= self.RATE*self.DURATION/self.CHUNK:
            data = stream.read(self.CHUNK, exception_on_overflow=False)
            if pass_chunk < self.count_pass_chunk:
                pass_chunk += 1
                print('!__PassChunk__!')
                continue
            if not start_rec:
                self.logger.info("WiFi listener: Listening...") 
                array = torch.frombuffer(data, dtype=torch.int16)
                signal = int16_to_float32(array)
                mel_spec = self.mel_spectrogram(signal).squeeze().numpy()**.5
                for col in mel_spec[-5]:
                    if col > self.threshold:
                        start_rec = True
                        self.logger.info('WiFi listener: Found Start!')
                        break
            if start_rec:
                self.logger.info('WiFi listener: start_rec')
                stop_critery += 1
                frames.append(np.frombuffer(data, dtype=np.int16))

        self.logger.info("WiFi listener: Finished recording.")
        stream.stop_stream()
        stream.close()
        audio.terminate()


        text_result = decoder(np.array(frames).ravel()[int(self.RATE/1.5):], self.threshold)
        self.logger.info(f"WiFi listener: result: {text_result}")
        return text_result


    def add_network_configuration(self, row_wifi_conf:str)->None:
        conf_list = row_wifi_conf[4:].split('Pass:')
        conf_unit = 'network={\n\tssid="' + conf_list[0] + '"\n\tpsk="'  + conf_list[1] + '"\n}'
        with open(self.wpa_supplicant_conf_path, 'a') as file:
            file.write(f'\n{conf_unit}\n')

        self.logger.info(f"WiFi listener: Added new network configuration: {conf_unit}")
        subprocess.run(['reboot'], check=True)

    def __call__(self)->None:
        self.system_sound.play_system_sound('wifi_instruction')
        while True:
            try:
                self.add_network_configuration(self.listen_WiFi())
                break
            except Exception as e:
                self.logger.error(f"Wifi connect error: {e}")
                self.system_sound.play_system_sound('faild_decoding')


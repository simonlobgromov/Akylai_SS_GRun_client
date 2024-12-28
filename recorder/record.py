import torch
import scipy.io.wavfile as wavfile
from collections import deque

class Recording:

    def __init__(self, config, logger)->None:
        self.logger = logger
        self.REC_BUFFER_SIZE = config.REC_BUFFER_SIZE
        self.MIN_NUM_CHUNKS = config.MIN_NUM_CHUNKS
        self.NUM_EMPTY_END_CHUNKS = config.NUM_EMPTY_END_CHUNKS
        self.TOLERANCE = config.TOLERANCE
        self.THRESHOLD_VAD = config.THRESHOLD_VAD
        self.REC_PATH = config.REC_PATH
        self.file_created = False


    def __call__(self, communication, vad)->None:

        buffer = deque(maxlen=self.REC_BUFFER_SIZE)
        audio = []
        start_critery = False
        stop_critery = False
        min_num_chunks = self.MIN_NUM_CHUNKS
        num_empty_end_chunks = self.NUM_EMPTY_END_CHUNKS
        tolerance = self.TOLERANCE
        skeep_iter = True # need more then 1 (may be)

        vad.reset_states()
        self.logger.info('recorder is listening')
        while True:
            data = communication.stream.read(communication.CHUNK, exception_on_overflow=False)
            chunk = torch.frombuffer(data, dtype=torch.float32)
            if skeep_iter:
                skeep_iter = False
                continue

            vad_proba = vad.process_chunk(chunk)

            if start_critery:
                audio.append(chunk)
                if vad_proba <= self.THRESHOLD_VAD:
                    tolerance = self.TOLERANCE
                    if num_empty_end_chunks > 0:
                        num_empty_end_chunks -= 1
                    else:
                        stop_critery = True
                else:
                    if tolerance > 0:
                        tolerance -= 1
                    else:
                        num_empty_end_chunks = self.NUM_EMPTY_END_CHUNKS
                
            else:
                buffer.append(chunk)
                if min_num_chunks > 0:
                    min_num_chunks -= 1
                    if vad_proba > self.THRESHOLD_VAD:
                        start_critery = True
                        audio.extend(buffer)
                        self.logger.info(f'#___START REC___ VAD_prob: {vad_proba} #')

                else:
                    stop_critery = True

            if stop_critery:
                self.logger.info(f'#___STOP REC___ VAD_prob: {vad_proba} #')
                break


        if len(audio) > 10: # add into CONFIG !!!
            self.file_created = True
            path = self.REC_PATH
            waveform = torch.cat(audio)
            self.logger.info('Start saving file')
            wavfile.write(path, communication.RATE, waveform.numpy())
            self.logger.info('File saved')
        else:
            self.logger.info('File not created!!')
            self.file_created = False

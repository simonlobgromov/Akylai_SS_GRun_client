import torch
# import scipy.io.wavfile as wavfile
from collections import deque
import io
import wave

class Recording:

    def __init__(self, config, logger)->None:
        self.logger = logger
        self.REC_BUFFER_SIZE = config.REC_BUFFER_SIZE
        self.MIN_NUM_CHUNKS = config.MIN_NUM_CHUNKS
        self.NUM_EMPTY_END_CHUNKS = config.NUM_EMPTY_END_CHUNKS
        self.TOLERANCE = config.TOLERANCE
        self.THRESHOLD_VAD = config.THRESHOLD_VAD
        # self.REC_PATH = config.REC_PATH


    def __call__(self, communication, vad)->bytes:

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
            chunk_bytes = communication.stream.read(communication.CHUNK, exception_on_overflow=False)
            chunk = torch.frombuffer(chunk_bytes, dtype=torch.float32)
            if skeep_iter:
                skeep_iter = False
                continue

            vad_proba = vad.process_chunk(chunk)

            if start_critery:
                audio.append(chunk_bytes)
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
                buffer.append(chunk_bytes)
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
            self.logger.info('File created')

            buffer_res = io.BytesIO()
            with wave.open(buffer_res, 'wb') as wf:
                wf.setnchannels(communication.CHANNELS)
                wf.setsampwidth(communication.audio.get_sample_size(communication.FORMAT))
                wf.setframerate(communication.RATE)
                audio_binary = b''.join(audio)
                wf.writeframes(audio_binary)
            
            buffer_res.seek(0)
            wav_bytes = buffer_res.getvalue()
            
            self.logger.info('Audio prepared for sending')
            return wav_bytes

            # path = self.REC_PATH
            # waveform = torch.cat(audio)
            # self.logger.info('Start saving file')
            # wavfile.write(path, communication.RATE, waveform.numpy())
            
        else:
            self.logger.info('File not created!!')
            return None

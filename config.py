from dataclasses import dataclass, field
import pyaudio

@dataclass
class Config:
    """
    Configuration class for recording and speech detection parameters.

    Attributes:
        FORMAT (pyaudio.paFloat32): Audio stream data format. Typically uses `pyaudio.paFloat32`.
        CHANNELS (int): Number of channels in the audio stream. A value of 1 indicates mono audio.
        RATE (int): Sampling rate of the audio (in Hz). A value of 16000 is standard for speech processing.
        CHUNK (int): Size of an audio chunk (in samples) read at each step. For example, 1280 samples per chunk.
        WW_BUFFER_SIZE (int): Buffer size for processing wake word detection.
        THRESHOLD_WW (float): Probability threshold for detecting the wake word. A value between 0 and 1.
        THRESHOLD_VAD (float): Probability threshold for Voice Activity Detection (VAD) to determine the presence of speech. A value between 0 and 1.
        HOLD_COUNT (int): Number of consecutive chunks that must meet the wake word threshold for activation.
        
        REC_BUFFER_SIZE (int): Buffer size (in seconds) to store audio fragments before starting recording.
        min_time (int): Minimum recording duration (in seconds). Used to calculate `MIN_NUM_CHUNKS`.
        MIN_NUM_CHUNKS (int): Minimum number of chunks required before speech processing starts. Calculated as `min_time * RATE / CHUNK`.
        NUM_EMPTY_END_CHUNKS (int): Maximum number of empty chunks (without speech) allowed at the end of the recording before stopping.
        TOLERANCE (int): Number of chunks below the VAD threshold allowed before `NUM_EMPTY_END_CHUNKS` resets.
        REC_PATH (str): Path to save the recorded audio file. Default is `./recorder/recording.wav`.
    """   


    FORMAT = pyaudio.paFloat32
    CHANNELS: int = 1
    RATE: int = 16000
    CHUNK: int = 1280
    WW_BUFFER_SIZE: int = 13
    THRESHOLD_WW: float = .95
    THRESHOLD_VAD: float = .7
    HOLD_COUNT: int = 13
    TIME_RESET_VAD: int = 10
    NUM_ITER_RESET_VAD: int = TIME_RESET_VAD * RATE // CHUNK
    # REC
    REC_BUFFER_SIZE: int = 5
    min_time: int = 6
    MIN_NUM_CHUNKS = int(min_time * RATE / CHUNK)
    NUM_EMPTY_END_CHUNKS: int = 15
    TOLERANCE: int = 3
    VAD_model_path: str = './VAD_model/silero_vad_old_1280.jit'  # './VAD_model/silero_vad_16k_op15.onnx'
    SERVER_URL: str = "http://50.217.254.161:40967/process_audio/"
    # system sounds
    TASK_SOUNDS: dict = field(default_factory=lambda: {
        'click': './service_sounds/wavs/click.wav',
        'no_server_connect': './service_sounds/wavs/without_internet_server_sleep.wav'
        })



    # FORMAT = pyaudio.paFloat32
    # CHANNELS: int = 1
    # RATE: int = 16000
    # CHUNK: int = 512 #1280
    # WW_BUFFER_SIZE: int = 13 * 3
    # THRESHOLD_WW: float = .95
    # THRESHOLD_VAD: float = .7
    # HOLD_COUNT: int = 13 * 3
    # TIME_RESET_VAD: int = 10
    # NUM_ITER_RESET_VAD: int = TIME_RESET_VAD * RATE // CHUNK
    # # REC
    # REC_BUFFER_SIZE: int = 5 * 3
    # min_time: int = 6
    # MIN_NUM_CHUNKS = int(min_time * RATE / CHUNK)
    # NUM_EMPTY_END_CHUNKS: int = 20 * 2.5
    # TOLERANCE: int = 3 * 3
    # REC_PATH: str = './recorder/recording.wav'
    # VAD_model_path: str = './VAD_model/silero_vad_new_512.jit'  # './VAD_model/silero_vad_16k_op15.onnx'

 
import torch
from torch import nn
import dataclasses
import torchaudio
import torchaudio.functional
import torch.nn.functional as F
from typing import Tuple, Union, List, Callable, Optional
import pyaudio
import numpy as np
from collections import deque



@dataclasses.dataclass
class TaskConfig:
    batch_size: int = 64
    learning_rate: float = 3e-4
    weight_decay: float = 1e-5
    num_epochs: int = 12
    n_mels: int = 40
    cnn_out_channels: int = 8
    kernel_size: Tuple[int, int] = (5, 20)
    stride: Tuple[int, int] = (2, 8)
    hidden_size: int = 64
    gru_num_layers: int = 2
    bidirectional: bool = False
    num_classes: int = 2
    sample_rate: int = 16000
    device: torch.device = torch.device(
        'cuda:0' if torch.cuda.is_available() else 'cpu')

class LogMelspec:

    def __init__(self, is_train, config):
        # with augmentations
        if is_train:
            self.melspec = nn.Sequential(
                torchaudio.transforms.MelSpectrogram(
                    sample_rate=config.sample_rate,
                    n_fft=400,
                    win_length=400,
                    hop_length=160,
                    n_mels=config.n_mels
                ),
                torchaudio.transforms.FrequencyMasking(freq_mask_param=15),
                torchaudio.transforms.TimeMasking(time_mask_param=35),
            ).to(config.device)

        # no augmentations
        else:
            self.melspec = torchaudio.transforms.MelSpectrogram(
                sample_rate=config.sample_rate,
                n_fft=400,
                win_length=400,
                hop_length=160,
                n_mels=config.n_mels
            ).to(config.device)

    def __call__(self, batch):
        # already on device
        return torch.log(self.melspec(batch).clamp_(min=1e-9, max=1e9))


class Attention(nn.Module):

    def __init__(self, hidden_size: int):
        super().__init__()

        self.energy = nn.Sequential(
            nn.Linear(hidden_size, hidden_size),
            nn.Tanh(),
            nn.Linear(hidden_size, 1)
        )

    def forward(self, input):
        energy = self.energy(input)
        alpha = torch.softmax(energy, dim=-2)
        return (input * alpha).sum(dim=-2)

class CRNN(nn.Module):

    def __init__(self, config: TaskConfig):
        super().__init__()
        self.config = config

        self.conv = nn.Sequential(
            nn.Conv2d(
                in_channels=1, out_channels=config.cnn_out_channels,
                kernel_size=config.kernel_size, stride=config.stride
            ),
            nn.Flatten(start_dim=1, end_dim=2),
        )

        self.conv_out_frequency = (config.n_mels - config.kernel_size[0]) // \
            config.stride[0] + 1

        self.gru = nn.GRU(
            input_size=self.conv_out_frequency * config.cnn_out_channels,
            hidden_size=config.hidden_size,
            num_layers=config.gru_num_layers,
            dropout=0.1,
            bidirectional=config.bidirectional,
            batch_first=True
        )

        self.attention = Attention(config.hidden_size)
        self.classifier = nn.Linear(config.hidden_size, config.num_classes)


    # def forward(self, input, hidden_state=None):
    #     input = input.unsqueeze(dim=1)
    #     conv_output = self.conv(input).transpose(-1, -2)
    #     gru_output, hidden_state = self.gru(conv_output, hidden_state)
    #     context_vector = self.attention(gru_output)
    #     output = self.classifier(context_vector)
    #     return output, hidden_state

    def forward(self, input):
        input = input.unsqueeze(dim=1)
        conv_output = self.conv(input).transpose(-1, -2)
        gru_output, _ = self.gru(conv_output)
        contex_vector = self.attention(gru_output)
        output = self.classifier(contex_vector)
        return output


config = TaskConfig(hidden_size=32)
model = CRNN(config)
melspec = LogMelspec(is_train=False, config=TaskConfig)
model.load_state_dict(torch.load("./akylay_kws_V_1.pth", map_location=torch.device('cpu')))
model.eval()



# stream

FORMAT = pyaudio.paFloat32
CHANNELS = 1
RATE = 16000
CHUNK = 1280 #16000
BUFFER_SIZE = 13
THRESHOLD = .95


audio = pyaudio.PyAudio()
stream = audio.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

print("Recording...")

buffer = deque(maxlen=BUFFER_SIZE)
while True:
    data = stream.read(CHUNK)
    array = np.frombuffer(data, dtype=np.float32)
    buffer.append(array)
    if len(buffer) < BUFFER_SIZE:
        continue
    merged_array = np.concatenate(buffer)
    tensor_audio = torch.tensor(merged_array)
    energy = torch.norm(tensor_audio)
    alpha = 7 / energy
    tensor_audio *= alpha
    tensor_audio.clamp_(-1, 1)

    mel = melspec(tensor_audio.unsqueeze(dim=0))
    output = model(mel)
    prob_true = F.softmax(output, ).squeeze()[1].item()
    print(f'Probability of AkylAi: {prob_true}')
    if prob_true >= THRESHOLD:
        print('#_______ OY! _______#')
        break



print("Finished recording.")
stream.stop_stream()
stream.close()
audio.terminate()










# hidden_state = None
# while True:
#     data = stream.read(CHUNK)
#     array = np.frombuffer(data, dtype=np.float32)
#     mel = melspec(torch.tensor(array).unsqueeze(dim=0))
#     output, hidden_state = model(mel, hidden_state)
#     prob = F.softmax(output)
#     print(prob)
#     if prob.squeeze()[1].item() >= .4:
#         print('#_______ OY! _______#')
#         break



# print("Finished recording.")
# stream.stop_stream()
# stream.close()
# audio.terminate()
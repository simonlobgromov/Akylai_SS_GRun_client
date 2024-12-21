import torch
from torch import nn
import dataclasses
import torchaudio
import torch.nn.functional as F
from typing import Tuple, Union, List, Callable, Optional


@dataclasses.dataclass
class TaskConfig:
    target_energy: float = 7
    n_mels: int = 40
    cnn_out_channels: int = 8
    kernel_size: Tuple[int, int] = (5, 20)
    stride: Tuple[int, int] = (2, 8)
    hidden_size: int = 64
    gru_num_layers: int = 2
    bidirectional: bool = False
    num_classes: int = 2
    sample_rate: int = 16000
    device: torch.device = torch.device('cpu')

class LogMelspec:

    def __init__(self, config):
        self.melspec = torchaudio.transforms.MelSpectrogram(
            sample_rate=config.sample_rate,
            n_fft=400,
            win_length=400,
            hop_length=160,
            n_mels=config.n_mels
        ).to(config.device)

    def __call__(self, batch):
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
melspec = LogMelspec(config=TaskConfig)
checkpoint_path = "./wake_model/akylay_kws_V_1.pth"
checkpoint = torch.load(checkpoint_path, map_location=torch.device('cpu'))
model.load_state_dict(checkpoint)
model.eval()

def get_proba(audio:torch.tensor)->float:
    """
    Use wake word model to get probability. It`s not stream!
    The function equalizes the energy to the energy level of those audios
    on which the model was trained.
    
    Arg: 
        Audio as 1D torch tensor float32 16kHz of SR

    Returns:
        Value of key word probability as float.
    """
    energy = torch.norm(audio)
    alpha = config.target_energy / energy
    tensor_audio = alpha * audio
    tensor_audio.clamp_(-1, 1)
    mel = melspec(tensor_audio.unsqueeze(dim=0))
    output = model(mel)
    prob_true = F.softmax(output, ).squeeze()[1].item()
    return prob_true
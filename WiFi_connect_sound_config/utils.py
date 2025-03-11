import numpy as np
import torch
import torchaudio
from scipy.signal import find_peaks

sr = 16000
symbols = """ `1234567890-=qwertyuiop[]asdfghjkl;'zxcvbnm,./~!@#$%^&*()_+QWERTYUIOP{}ASDFGHJKL:"ZXCVBNM<>?"""
mel_ind_for_symbol = np.array([[20, 52],
                                [20, 60], [20, 66], [20, 72], [20, 78], [20, 83], [20, 88],
                                [26, 31], [31, 35], [31, 44], [31, 52], [31, 60], [31, 66],
                                [31, 72], [31, 78], [31, 83], [31, 88], [26, 40], [35, 40],
                                [40, 44], [40, 52], [40, 60], [40, 66], [40, 72], [40, 78],
                                [40, 83], [40, 88], [26, 48], [35, 48], [44, 48], [48, 52],
                                [48, 60], [48, 66], [48, 72], [48, 78], [48, 83], [48, 88],
                                [26, 56], [35, 56], [44, 56], [52, 56], [56, 60], [56, 66],
                                [56, 72], [56, 78], [56, 83], [56, 88], [26, 63], [35, 63],
                                [44, 63], [52, 63], [59, 63], [63, 66], [63, 72], [63, 78],
                                [63, 83], [63, 88], [26, 69], [35, 69], [44, 69], [52, 69],
                                [59, 69], [66, 69], [69, 72], [69, 78], [69, 83], [69, 88],
                                [26, 75], [35, 75], [44, 75], [52, 75], [59, 75], [66, 75],
                                [72, 75], [75, 78], [75, 83], [75, 88], [26, 81], [35, 81],
                                [44, 81], [52, 81], [59, 81], [66, 81], [72, 81], [78, 81],
                                [81, 83], [81, 88], [26, 86], [35, 86], [44, 86], [52, 86],
                                [59, 86],[66, 86]
                                ])


def int16_to_float32(tensor):
    return tensor.float() / 32768.0

def get_mel_ind(symb_mel_ind:tuple)->np.ndarray:
  arr = symb_mel_ind[1]['peak_heights']
  sorted_indices = np.argsort(arr)
  top_two_indices = sorted_indices[-2:]

  result = arr[np.isin(np.arange(len(arr)), top_two_indices)]
  return symb_mel_ind[0][[np.where(arr == value)[0][0] for value in result]]

def slicing(mel:np.ndarray, threshold:int=10)->list:
  ind_start = 0
  for ind, col in enumerate(mel[-5]):
    if col > threshold:
      print('___Found Start___')
      ind_start = ind+10
      break

  frames = []
  while True:
    frames.append(mel[:, ind_start-2: ind_start+8])
    ind_start += 10
    if mel[-5, ind_start+1] > threshold:
      print('___Found Stop___')
      break
  return frames#[:-1]


def decoder(code:np.ndarray, threshold:int=10)->str: # wav as numpy array to string
  signal = torch.from_numpy(code).unsqueeze(0).unsqueeze(0)
  signal = int16_to_float32(signal)
  mel_spectrogram = torchaudio.transforms.MelSpectrogram(
      sample_rate=sr,
      n_fft=512,
      hop_length=128,
      n_mels=128,
      f_min=1000.0,
      f_max=7500.0
  )

  mel_spec = mel_spectrogram(signal).squeeze().numpy()**.5

  frames = slicing(mel_spec, threshold)
  result_text = str()
  for frame in frames:
    frame_mean = frame.mean(axis=1)
    symb_mel_ind = find_peaks(frame_mean, height=np.quantile(frame_mean, .9))
    result_text += symbols[np.argmin(abs(mel_ind_for_symbol - get_mel_ind(symb_mel_ind)).mean(axis=1))]
  return result_text
import torch
import pyaudio
from collections import deque
from model import get_proba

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
    data = stream.read(CHUNK, exception_on_overflow=False)
    chunk = torch.frombuffer(data, dtype=torch.float32)
    buffer.append(chunk)
    if len(buffer) < BUFFER_SIZE:
        continue
    waveform = torch.concatenate(tuple(buffer))
    prob_true = get_proba(waveform)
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
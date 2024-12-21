import torch

def init_jit_model(model_path: str,
                   device=torch.device('cpu')):
    torch.set_grad_enabled(False)
    model = torch.jit.load(model_path, map_location=device)
    model.eval()
    print('#___vad model loaded___#')
    return model

checkpoint_path = "./VAD_model/silero_vad.jit"
model = init_jit_model(checkpoint_path)

def speech_detection(chank:torch.tensor, sr:int = 16000)->float:
    energy = torch.norm(chank)
    alpha = 1 / energy
    chank = alpha * chank
    chank.clamp_(-1, 1)
    new_confidence = model(chank, sr).item()
    return new_confidence
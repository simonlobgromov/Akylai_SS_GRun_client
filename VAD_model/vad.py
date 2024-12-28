import torch

class SileroVAD:
    def __init__(self, config, logger):
        self.logger = logger
        self.model_path = config.VAD_model_path
        self.model = torch.jit.load(self.model_path)
        self.logger.info(f'VAD {self.model_path} Loaded')
        self.reset_states()
        self.sample_rate = config.RATE
    
    def reset_states(self):
        self.logger.info('VAD reset state')
        self.model.reset_states()
        
    def process_chunk(self, audio_chunk):
        if not torch.is_tensor(audio_chunk):
            audio_chunk = torch.tensor(audio_chunk)
            
        if audio_chunk.dim() == 1:
            audio_chunk = audio_chunk.unsqueeze(0)
            
        out = self.model(audio_chunk, self.sample_rate)        
        return out.item()











# class SileroVAD: # onnx
#     def __init__(self, model_path, logger):
#         self.logger = logger
#         self.session = onnxruntime.InferenceSession(model_path)
#         self.logger.info(f'VAD {model_path} Loaded')
#         self.reset_states()
#         self.sample_rate = 16000
    
#     def reset_states(self):
#         self.logger.info('VAD reset state')
#         self._state = torch.zeros((2, 1, 128)).float()
#         # self._context = torch.zeros(0)
#         self._last_sr = 0
#         self._last_batch_size = 0

#     def process_chunk(self, audio_chunk):
#         if not torch.is_tensor(audio_chunk):
#             audio_chunk = torch.tensor(audio_chunk)
        
#         if audio_chunk.dim() == 1:
#             audio_chunk = audio_chunk.unsqueeze(0)
            
#         batch_size = audio_chunk.shape[0]
#         # context_size = 64
        
#         # if not len(self._context):
#         #     self._context = torch.zeros(batch_size, context_size)
        
#         # x = torch.cat([self._context, audio_chunk], dim=1)
        
#         ort_inputs = {
#             'input': audio_chunk.numpy(),
#             'state': self._state.numpy(),
#             'sr': np.array(self.sample_rate, dtype='int64')
#         }

#         out, state = self.session.run(None, ort_inputs)
#         self._state = torch.from_numpy(state)
#         # self._context = x[:, -context_size:]
        
#         return out[0][0]





# import torch

# def init_jit_model(model_path: str,
#                    device=torch.device('cpu')):
#     torch.set_grad_enabled(False)
#     model = torch.jit.load(model_path, map_location=device)
#     model.eval()
#     print('#___vad model loaded___#')
#     return model

# checkpoint_path = "./VAD_model/silero_vad.jit"
# model = init_jit_model(checkpoint_path)

# def speech_detection(chank:torch.tensor, sr:int = 16000)->float:
#     energy = torch.norm(chank)
#     alpha = 1 / energy
#     chank = alpha * chank
#     chank.clamp_(-1, 1)
#     new_confidence = model(chank, sr).item()
#     return new_confidence
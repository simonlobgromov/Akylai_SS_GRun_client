"""PyAudio Example: Record a few seconds of audio and save to a wave file."""
from Stream import SimpleMicStream
from gradio_client import Client, file

SimpleMicStream().recording()

client = Client("the-cramer-project/Wave2Vec_Kyrgyz")

result = client.predict(
                    file_=file('./sending.wav'),
                    api_name="/predict"
                )

print("Stt:", result)


# model = WakeRNN()
# model.load_state_dict(torch.load("./hotworddetector.pth"))
# print("Done")
# h = model.init_hidden(1)
# example, _ = torchaudio.load(f"{args.file_name}.wav")
# with torch.no_grad():
#     model.eval()
#     print(example.shape)
#     out, _ = model(example.unsqueeze(dim=1), h)
#     out = torch.softmax(out, dim=1)
#     out = torch.topk(input=out, k=1)
#     if out.indices[0][0] == 1: 
        
#         print(f"Salam Akylai Detected! with sureness {round(float(out.values[0][0]), 1) * 100}%")
#     else: 
#         print("Not detected!")
#         print(float(out.values[0][0])*100, "%")
#         print(out)
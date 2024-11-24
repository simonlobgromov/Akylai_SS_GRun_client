import requests


def send_file():
    # Replace 'your_filename.wav' with the actual filename of your audio file
    filename = '/root/akylai/sending.wav'

    # Open the audio file in binary mode
    with open(filename, 'rb') as f:
        audio_data = f.read()

        # Set the URL of your Cloud Run endpoint
        url = "https://white-7uxkwcnzva-uc.a.run.app/upload/"

        # Prepare the data to be sent
        files = {'audio': (filename, audio_data, 'audio/wav')}

        # Send the POST request using requests library
        response = requests.post(url, files=files)

        # Check for successful upload (consider adding error handling)
        if response.status_code == 200:
        # Save the response content (assuming it's the processed audio)
    
            with open("output.wav", 'wb') as f:
                f.write(response.content)
                print("Audio uploaded and response saved successfully!")
        else:
            print(f"Error uploading audio: {response.status_code}")
        
import cv2
import threading
from PIL import Image
import numpy as np


class Animate:

    """
    task list: 
        * recording
        * sending
        * play_answer
        * terminate_session
    """
    def __init__(self)->None:
        self.task = None

    def set_task(self, task:str)->None:
        self.task = task

    def play_gif(self, thread):

        gif_path = "./animation/listening.gif"
        gif = Image.open(gif_path)

        screen_width = 480
        screen_height = 480

        frames = []
        try:
            while True:
                frame = gif.copy().convert('RGB')
                frames.append(np.array(frame))
                gif.seek(gif.tell() + 1)
        except EOFError:
            pass


        gif_width, gif_height = frames[0].shape[1], frames[0].shape[0]
        scale_x = screen_width / gif_width
        scale_y = screen_height / gif_height
        scale = min(scale_x, scale_y)

        frames = [cv2.resize(frame, (int(gif_width * scale), int(gif_height * scale))) for frame in frames]
        frames = [cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) for frame in frames]

        cv2.namedWindow("GIF Animation", cv2.WND_PROP_FULLSCREEN)
        cv2.setWindowProperty("GIF Animation", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

        while True:
            if self.task == 'recording':
                pass

            elif self.task == 'sending':
                continue

            elif self.task == 'play_answer':
                pass

            elif self.task == 'terminate_session':
                break

            for frame in frames:
                cv2.imshow("GIF Animation", frame)
                if cv2.waitKey(100) & 0xFF == ord('q'):
                    self.task = 'terminate_session'
                    break

            if not thread.is_alive() or self.task == 'terminate_session':
                break

        cv2.destroyAllWindows()

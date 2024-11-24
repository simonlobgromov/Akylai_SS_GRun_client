import cv2
import numpy as np
from PIL import Image

def animate(thread):
    # Загрузка GIF-анимации с использованием Pillow
    gif_path = "./akylai.gif"
    gif = Image.open(gif_path)

    # Получаем размеры экрана
    screen_width = 480
    screen_height = 480

    # Получаем кадры из GIF
    frames = []
    try:
        while True:
            frame = gif.copy().convert('RGB')
            frames.append(np.array(frame))
            gif.seek(gif.tell() + 1)
    except EOFError:
        pass

    # Определяем размеры кадра GIF и масштабируем его до размеров экрана
    gif_width, gif_height = frames[0].shape[1], frames[0].shape[0]
    scale_x = screen_width / gif_width
    scale_y = screen_height / gif_height
    scale = min(scale_x, scale_y)

    # Масштабируем все кадры
    frames = [cv2.resize(frame, (int(gif_width * scale), int(gif_height * scale))) for frame in frames]
    frames = [cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) for frame in frames]
    # Показать анимацию в полноэкранном режиме с помощью OpenCV
    # cv2.namedWindow("GIF Animation", cv2.WND_PROP_FULLSCREEN)
    # cv2.setWindowProperty("GIF Animation", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    while True:
        for frame in frames:
            cv2.imshow("GIF Animation", frame)
            if cv2.waitKey(100) & 0xFF == ord('q'):
                break
            
        if not thread.is_alive():
            break
        

        

    # cv2.destroyAllWindows()
import logging
from datetime import datetime

class CustomLogger:

    def __init__(self, log_file='app.log'):
        self.formatter = logging.Formatter(
            '%(asctime)s.%(msecs)03d - %(name)s - %(levelname)s - %(message)s'
        )
        
        self.logger = logging.getLogger('CustomLogger')
        self.logger.handlers = []
        self.logger.setLevel(logging.DEBUG)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(self.formatter)
        self.logger.addHandler(file_handler)
        
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(self.formatter)
        self.logger.addHandler(console_handler)
    
    def debug(self, message):
        self.logger.debug(message)
    
    def info(self, message):
        self.logger.info(message)
    
    def warning(self, message):
        self.logger.warning(message)
    
    def error(self, message):
        self.logger.error(message)
    
    def critical(self, message):
        self.logger.critical(message)


# from logger import CustomLogger

# # Создаем экземпляр логгера
# logger = CustomLogger()

# # Использование
# logger.info("Начало выполнения операции")
# try:
#     # Ваш код
#     result = some_function()
#     logger.debug(f"Результат операции: {result}")
# except Exception as e:
#     logger.error(f"Произошла ошибка: {str(e)}")
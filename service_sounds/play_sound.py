import subprocess

class SystemSound:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

    def play_system_sound(self,task:str)->None:
        task_conf = self.config.TASK_SOUNDS
        command = ["aplay", task_conf[task]]
        self.logger.info(f'Play {task} sound task!')
        try:
            result = subprocess.run(command, check=True, text=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Fucking ERROR: {str(e.stderr)}")
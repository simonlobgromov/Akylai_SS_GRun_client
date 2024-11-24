import subprocess

class MakeSettings:
    """
    A class for executing tasks defined in a configuration list.

    This class dynamically invokes methods by their names using a configuration provided during initialization.

    Attributes:
    ----------
    settings_config : list
        A list of tasks, where each task is represented as a dictionary with two keys:
        - 'task': the name of the method to invoke (string).
        - 'args': a dictionary of arguments to pass to the method.

    Methods:
    -------
    set_volume(value: int) -> None:
        Sets the value of volume using a Linux command (`amixer`).

    __call__() -> None:
        Iterates through the configuration list and invokes the specified methods with their arguments.
    """

    def __init__(self, settings_config:list):
        self.settings_config = settings_config

    def set_volume(self, value)->None:
        set_ = f"amixer set 'Speaker Driver' {round(value * .9)}%"
        subprocess.run(set_, shell=True)

    def __call__(self)->None:
        if len(self.settings_config) > 0:
            for task in self.settings_config:
                method_name = task['task']
                args_ = task['args']
                getattr(self, method_name)(**args_)
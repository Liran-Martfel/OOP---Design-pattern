from abc import ABC, abstractmethod


class CarInfo(ABC):
    def __init__(self):
        print("System ready")

    @abstractmethod
    def show_fuel_status(self):
        pass

    @abstractmethod
    def show_location(self):
        pass
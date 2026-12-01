from fuel_status import Fuel_Status
from engine import Driving
from location import Location
from car_info import CarInfo


class Facade(CarInfo):
    def __init__(self):
        super().__init__()
        self.location = Location()
        self.engine = Driving()
        self.status = Fuel_Status()

    def start_driving(self):
        self.engine.start_driving()

    def stop_driving(self):
        self.engine.stop_driving()

    def increase_speed(self):
        self.engine.increase_speed()

    def decrease_speed(self):
        self.engine.decrease_speed()

    def turn_right(self):
        self.engine.driving_right()

    def turn_left(self):
        self.engine.driving_left()

    def show_fuel_status(self):
        return self.status.show_fuel_status()

    def show_location(self):
        return self.location.show_location()

    def drive(self):
        direction = self.engine.way_of_driving
        distance = self.engine.speed
        self.location.move(direction, distance)
        self.status.calculate_fuel_status(distance)

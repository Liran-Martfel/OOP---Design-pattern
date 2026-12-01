from car_info import CarInfo


class Proxy(CarInfo):
    def __init__(self, car):
        super().__init__()
        self.car = car

    def show_fuel_status(self):
        return self.car.show_fuel_status()

    def show_location(self):
        return self.car.show_location()
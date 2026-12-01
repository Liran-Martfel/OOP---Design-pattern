from Facade import Facade
from proxy import Proxy

car = Facade()
viewer = Proxy(car)

car.start_driving()
car.increase_speed()
car.increase_speed()
car.increase_speed()
car.drive()
car.turn_right()
car.drive()

viewer.show_fuel_status()
viewer.show_location()
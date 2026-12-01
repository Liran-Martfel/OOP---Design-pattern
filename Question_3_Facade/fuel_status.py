class Fuel_Status:
    def __init__(self):
        self.full_tank = 100
        self.fuel_status = 20
        self.liter_per_kilometer = 0.08
        self.start_kilometer_drive = 12000
        self.kilometer_drove_overall = 0
        self.fuel_spend = 0

    def calculate_fuel_status(self, kilometers):
        self.fuel_spend = self.liter_per_kilometer * kilometers

        if self.fuel_spend > self.fuel_status:
            possible_km = self.fuel_status / self.liter_per_kilometer
            self.kilometer_drove_overall += possible_km
            self.fuel_status = 0
            print(f"You ran out of fuel after {round(possible_km, 1)} KM")
        else:
            self.kilometer_drove_overall += kilometers
            self.fuel_status = self.fuel_status - self.fuel_spend

    def show_fuel_status(self):
        print(f"you have {round(self.fuel_status, 2)} liters left in the tank")
        return round(self.fuel_status, 2)

    def kilometer_drove(self):
        print(f"you drove {self.kilometer_drove_overall} KM")

    def show_range(self):
        km_left = self.fuel_status / self.liter_per_kilometer
        print(f"You have {round(km_left, 1)} KM left")
        if self.fuel_status < 1:
            print("You must fill up the fuel tank")
        elif self.fuel_status < 3:
            print("You need to fill up the fuel tank")
        elif self.fuel_status < 5:
            print("You should fill up the fuel tank")


if __name__ == "__main__":
    car = Fuel_Status()

    while True:
        try:
            km = float(input("How many KM did you drive? "))
            break
        except ValueError:
            print("Please enter a number")

    car.calculate_fuel_status(km)
    car.show_fuel_status()
    car.kilometer_drove()
    car.show_range()
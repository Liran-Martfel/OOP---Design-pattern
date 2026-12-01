class Driving:
    def __init__(self):
        self.is_driving = False
        self.speed = 0
        self.way_of_driving = "North"

    def start_driving(self):
        self.is_driving = True
        print("Enjoy your driving :)")

    def stop_driving(self):
        print("I hope you had safe driving :)")
        self.speed = 0
        self.is_driving = False

    def increase_speed(self):
        if self.is_driving:
            self.speed += 1
            return self.speed
        return None

    def decrease_speed(self):
        if self.speed > 0:
            self.speed -= 1
            return self.speed
        return None

    def driving_right(self):
        if self.way_of_driving == "East":
            self.way_of_driving = "South"
            print("You are Turning right to South")

        elif self.way_of_driving == "South":
            self.way_of_driving = "West"
            print("You are Turning right to West")

        elif self.way_of_driving == "West":
            self.way_of_driving = "North"
            print("You are Turning right to North")

        elif self.way_of_driving == "North":
            self.way_of_driving = "East"
            print("You are Turning right to East")

    def driving_left(self):
        if self.way_of_driving == "West":
            self.way_of_driving = "South"
            print("You are Turning left to South")

        elif self.way_of_driving == "South":
            self.way_of_driving = "East"
            print("You are Turning left to East")

        elif self.way_of_driving == "East":
            self.way_of_driving = "North"
            print("You are Turning left to North")

        elif self.way_of_driving == "North":
            self.way_of_driving = "West"
            print("You are Turning left to West")



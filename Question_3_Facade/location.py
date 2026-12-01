class Location:
    def __init__(self):
        self.x = 0
        self.y = 0

    def show_location(self):
        print(f"You are at ({self.x}, {self.y})")
        return self.x, self.y

    def move(self, direction, distance):
        if direction == "North":
            self.y += distance
        elif direction == "South":
            self.y -= distance
        elif direction == "East":
            self.x += distance
        elif direction == "West":
            self.x -= distance

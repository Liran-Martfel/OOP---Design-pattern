import importlib

SpaceshipState = importlib.import_module("new game").SpaceshipState


class WinState(SpaceshipState):
    def take_hit(self, ship, damage):
        print("You already won!")

    def repair(self, ship, amount):
        print("You already won!")

    def complete_level(self, ship):
        print("All levels completed - you won!")

    @property
    def name(self):
        return "Game Over - Win"

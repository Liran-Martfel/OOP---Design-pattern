import importlib

SpaceshipState = importlib.import_module("new game").SpaceshipState

class LoseState(SpaceshipState):
    def take_hit(self, ship, damage):
        print("Game over - you lost.")

    def repair(self, ship, amount):
        print("Game over - cannot repair.")

    def complete_level(self, ship):
        print("Game over - cannot advance.")

    @property
    def name(self):
        return "Game Over - Lose"

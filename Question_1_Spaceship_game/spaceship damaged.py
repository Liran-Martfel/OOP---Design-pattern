import importlib

SpaceshipState = importlib.import_module("new game").SpaceshipState


class DangerState(SpaceshipState):
    def take_hit(self, ship, damage):
        ship.decrease_hp(damage)
        print(f"Critical hit! -{damage} HP = {ship.hp}")
        ship.update_state_by_hp()

    def repair(self, ship, amount):
        ship.increase_hp(amount)
        print(f"Repaired. HP = {ship.hp}")
        ship.update_state_by_hp()

    def complete_level(self, ship):
        print("Warning: completing level in danger!")
        ship.advance_level()

    @property
    def name(self):
        return "Danger"

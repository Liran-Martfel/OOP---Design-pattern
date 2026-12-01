from abc import ABC, abstractmethod
import importlib

class SpaceshipState(ABC):
    @abstractmethod
    def take_hit(self, ship, damage): ...

    @abstractmethod
    def repair(self, ship, amount): ...

    @abstractmethod
    def complete_level(self, ship): ...

    @property
    @abstractmethod
    def name(self): ...


def _load_state(file_name, class_name):
    module = importlib.import_module(file_name)
    return getattr(module, class_name)

class Spaceship:
    MAX_HP = 50
    DANGER_THRESHOLD = 20
    MAX_LEVEL = 3

    def __init__(self):
        self.hp = 0
        self.level = 0
        self.state = None
        self.new_game()

    def new_game(self):
        NormalState = _load_state("spaceship is safe", "NormalState")
        self.hp = Spaceship.MAX_HP
        self.level = 1
        self.set_state(NormalState())

    def take_hit(self, damage):
        self.state.take_hit(self, damage)

    def repair(self, amount):
        self.state.repair(self, amount)

    def complete_level(self):
        self.state.complete_level(self)

    def update_state_by_hp(self):
        NormalState = _load_state("spaceship is safe", "NormalState")
        DangerState = _load_state("spaceship damaged", "DangerState")
        LoseState = _load_state("game over loss", "LoseState")

        if self.hp <= 0:
            self.hp = 0
            self.set_state(LoseState())
        elif self.hp <= Spaceship.DANGER_THRESHOLD:
            if not isinstance(self.state, DangerState):
                self.set_state(DangerState())
        else:
            if not isinstance(self.state, NormalState):
                self.set_state(NormalState())

    def advance_level(self):
        if self.level >= Spaceship.MAX_LEVEL:
            WinState = _load_state("game over win", "WinState")
            self.set_state(WinState())
        else:
            self.level += 1
            print(f"Advanced to level {self.level}")

    def set_state(self, new_state):
        self.state = new_state
        print(f">> State: {self.state.name}")

    def decrease_hp(self, amount):
        self.hp -= amount

    def increase_hp(self, amount):
        self.hp = min(Spaceship.MAX_HP, self.hp + amount)

import importlib

Spaceship = importlib.import_module("new game").Spaceship

if __name__ == "__main__":
    ship = Spaceship()

    ship.take_hit(15)
    ship.complete_level()
    ship.take_hit(20)
    ship.repair(10)
    ship.complete_level()
    ship.complete_level()
    ship.take_hit(10)

    print("\n--- New Game ---")
    ship.new_game()
    ship.take_hit(20)
    ship.take_hit(35)
    ship.complete_level()

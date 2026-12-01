from abc import ABC, abstractmethod
from enum import Enum
import datetime

class LogLevel(Enum):
    INFO = 1
    ERROR = 2
    FATAL = 3

class Logger(ABC):
    def __init__(self, level):
        self.level = level
        self._next_logger: Logger = None

    def set_next(self, next_logger):
        self._next_logger = next_logger
        return next_logger

    def log_message(self, level: LogLevel, message):
        if level.value >= self.level.value:
            self.write(message)

        if self._next_logger is not None:
            self._next_logger.log_message(level, message)

    @abstractmethod
    def write(self, message):
        pass


class ConsoleLogger(Logger):
    def write(self, message):
        print(f"[INFO] {datetime.datetime.now()}: {message}")


class FileLogger(Logger):
    def __init__(self, level: LogLevel, filename = "app_errors.log"):
        super().__init__(level)
        self.filename = filename

    def write(self, message):
        log_entry = f"[ERROR] {datetime.datetime.now()}: {message}"
        print(log_entry)
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")


class SMSSender:
    @staticmethod
    def send_sms(phone_number, message):
        print(f"\n--- [SMS GATEWAY] ---")
        print(f"Sending SMS to {phone_number}: {message}")
        print(f"----------------------\n")


class FatalLogger(Logger):
    def __init__(self, level: LogLevel, phone_number, filename = "app_fatal.log"):
        super().__init__(level)
        self.phone_number = phone_number
        self.filename = filename

    def write(self, message):
        log_entry = f"[FATAL] {datetime.datetime.now()}: {message}"
        print(log_entry)

        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")

        SMSSender.send_sms(self.phone_number, f"CRITICAL ERROR: {message}")


if __name__ == "__main__":
    logger_chain = ConsoleLogger(LogLevel.INFO)
    error_logger = logger_chain.set_next(FileLogger(LogLevel.ERROR))
    fatal_logger = error_logger.set_next(FatalLogger(LogLevel.FATAL, phone_number="+972-50-0000000"))

    print("=== Test 1: Sending INFO log ===")
    logger_chain.log_message(LogLevel.INFO, "System started successfully.")

    print("\n=== Test 2: Sending ERROR log ===")
    logger_chain.log_message(LogLevel.ERROR, "Database connection timeout.")

    print("\n=== Test 3: Sending FATAL log ===")
    logger_chain.log_message(LogLevel.FATAL, "Server out of memory! System crashing.")
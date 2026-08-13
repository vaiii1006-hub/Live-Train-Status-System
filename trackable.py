from abc import ABC, abstractmethod


class Trackable(ABC):

    @abstractmethod
    def get_current_location(self) -> str: ...

    @abstractmethod
    def get_delay_minutes(self) -> int: ...

    @abstractmethod
    def get_status(self) -> str: ...

    @abstractmethod
    def refresh(self) -> None: ...
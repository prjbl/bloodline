from abc import ABC, abstractmethod
from typing import Generator

class IGamepad(ABC):

    @abstractmethod
    def get_next_event(self) -> Generator[dict] | None: pass
    
    @abstractmethod
    def get_pressed_buttons(
        self,
        event_button: str,
        event_released: bool,
        pressed_buttons: set[str]
    ) -> Generator[set[str]]:
        if not event_released and not event_button in pressed_buttons:
            pressed_buttons.add(event_button)

        if event_released and event_button in pressed_buttons:
            pressed_buttons.remove(event_button)
        return pressed_buttons
from typing import Generator, override

from XInput import (
    get_connected,
    get_events,
    EVENT_BUTTON_PRESSED,
    EVENT_BUTTON_RELEASED,
    EVENT_TRIGGER_MOVED,
    BUTTON_A,
    BUTTON_B,
    BUTTON_X,
    BUTTON_Y,
    BUTTON_START,
    BUTTON_BACK,
    BUTTON_LEFT_THUMB,
    BUTTON_RIGHT_THUMB,
    BUTTON_LEFT_SHOULDER,
    BUTTON_RIGHT_SHOULDER,
    BUTTON_DPAD_UP,
    BUTTON_DPAD_DOWN,
    BUTTON_DPAD_LEFT,
    BUTTON_DPAD_RIGHT,
    LEFT,
    RIGHT,
)

from infrastructure.config import GamepadButtons
from infrastructure.interfaces import IGamepad

_BUTTON_MAPPING: dict[int, str] = {
    BUTTON_Y: GamepadButtons.BTN_NORTH.value,
    BUTTON_B: GamepadButtons.BTN_EAST.value,
    BUTTON_A: GamepadButtons.BTN_SOUTH.value,
    BUTTON_X: GamepadButtons.BTN_WEST.value,
    BUTTON_START: GamepadButtons.BTN_START.value,
    BUTTON_BACK: GamepadButtons.BTN_SELECT.value,
    BUTTON_LEFT_THUMB: GamepadButtons.BTN_THUMB_L.value,
    BUTTON_RIGHT_THUMB: GamepadButtons.BTN_THUMB_R.value,
    BUTTON_LEFT_SHOULDER: GamepadButtons.BUMPER_L.value,
    BUTTON_RIGHT_SHOULDER: GamepadButtons.BUMPER_R.value,
    BUTTON_DPAD_UP: GamepadButtons.DPAD_UP.value,
    BUTTON_DPAD_DOWN: GamepadButtons.DPAD_DOWN.value,
    BUTTON_DPAD_LEFT: GamepadButtons.DPAD_LEFT.value,
    BUTTON_DPAD_RIGHT: GamepadButtons.DPAD_RIGHT.value,
}

_TRIGGER_MAPPING: dict[int, str] = {
    LEFT: GamepadButtons.TRIGGER_L.value,
    RIGHT: GamepadButtons.TRIGGER_R.value,
}

class GamepadWindows(IGamepad):

    def __init__(self):
        self._pressed_buttons: set[str] = set()


    @override
    def get_next_event(self) -> Generator[dict] | None:
        # Delegation method is required to be able to return a generator or none
        gamepad_connected: bool = any(gamepad for gamepad in get_connected())

        if not gamepad_connected: return
        return self._get_next_win_event()


    @override
    def get_pressed_buttons(self, event_button: str, event_released: bool) -> Generator[set[str]]:
        return super().get_pressed_buttons(
            event_button=event_button,
            event_released=event_released,
            pressed_buttons=self._pressed_buttons
        )


    def _get_next_win_event(self) -> Generator[dict]:
        while True:
            for event in get_events():
                if event.user_index != 0: continue

                is_button_event: bool = event.type in (
                    EVENT_BUTTON_PRESSED,
                    EVENT_BUTTON_RELEASED
                )
                is_trigger_event: bool = event.type == EVENT_TRIGGER_MOVED

                if not is_button_event and not is_trigger_event: continue
                if is_trigger_event and not event.value.is_integer(): continue

                yield {
                    'name': (
                        _BUTTON_MAPPING[event.button_id] if is_button_event
                        else _TRIGGER_MAPPING[event.trigger]
                    ),
                    'released': (
                        event.type == EVENT_BUTTON_RELEASED if is_button_event
                        else event.value == 0
                    )
                }
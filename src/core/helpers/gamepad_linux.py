from time import sleep
from typing import Generator, override

from evdev import InputDevice, list_devices, ecodes

from infrastructure.config import GamepadButtons
from infrastructure.interfaces import IGamepad

_BUTTON_MAPPING: dict[int, str] = {
    ecodes.BTN_NORTH: GamepadButtons.BTN_WEST.value,
    ecodes.BTN_EAST: GamepadButtons.BTN_EAST.value,
    ecodes.BTN_SOUTH: GamepadButtons.BTN_SOUTH.value,
    ecodes.BTN_WEST: GamepadButtons.BTN_NORTH.value,
    ecodes.BTN_START: GamepadButtons.BTN_START.value,
    ecodes.BTN_SELECT: GamepadButtons.BTN_SELECT.value,
    ecodes.BTN_THUMBL: GamepadButtons.BTN_THUMB_L.value,
    ecodes.BTN_THUMBR: GamepadButtons.BTN_THUMB_R.value,
    ecodes.BTN_TL: GamepadButtons.BUMPER_L.value,
    ecodes.BTN_TR: GamepadButtons.BUMPER_R.value,
    ecodes.ABS_Z: GamepadButtons.TRIGGER_L.value,
    ecodes.ABS_RZ: GamepadButtons.TRIGGER_R.value,
}

_DPAD_MAPPING: dict[tuple[int, int], str] = {
    # pressed
    (ecodes.ABS_HAT0Y, -1): GamepadButtons.DPAD_UP.value,
    (ecodes.ABS_HAT0Y, 1): GamepadButtons.DPAD_DOWN.value,
    (ecodes.ABS_HAT0X, -1): GamepadButtons.DPAD_LEFT.value, 
    (ecodes.ABS_HAT0X, 1): GamepadButtons.DPAD_RIGHT.value,

    # released
    (ecodes.ABS_HAT0X, 0): GamepadButtons.DPAD_X.value,
    (ecodes.ABS_HAT0Y, 0): GamepadButtons.DPAD_Y.value,
}

class GamepadLinux(IGamepad):

    def __init__(self):
        self._pressed_buttons: set[str] = set()


    @override
    def get_next_event(self) -> Generator[dict] | None:
        # Delegation method is required to be able to return a generator or none
        gamepad: InputDevice | None = self._get_gamepad()

        if not gamepad: return
        return self._get_next_linux_event(gamepad)


    @override
    def get_pressed_buttons(self, event_button: str, event_released: bool) -> Generator[set[str]]:
        if self._is_dpad_release(event_button):
            # Additional check prevents removing wrong items when spamming buttons
            button_to_remove: str | None = self._resolve_dpad_buttons_to_release(event_button)

            if not button_to_remove: return

            self._pressed_buttons.remove(button_to_remove)
            return self._pressed_buttons
        
        return super().get_pressed_buttons(
            event_button=event_button,
            event_released=event_released,
            pressed_buttons=self._pressed_buttons
        )


    def _get_gamepad(self) -> InputDevice | None:
        devices: list[InputDevice] = [InputDevice(path) for path in list_devices()]
                    
        for device in devices:
            cap: dict[int, list[int]] = device.capabilities()
            
            if ecodes.BTN_GAMEPAD in cap.get(ecodes.EV_KEY, []):
                return device
        return None


    def _get_next_linux_event(self, gamepad: InputDevice) -> Generator[dict, None]:
        try:
            for event in gamepad.read_loop():
                is_key_event: bool = event.type == ecodes.EV_KEY
                is_abs_event: bool = event.type == ecodes.EV_ABS

                if not is_key_event and not is_abs_event: continue

                code: int = event.code
                value: int | float = self._resolve_linux_event_value(code, event.value)

                if not value.is_integer(): continue

                is_button_event: bool = code in _BUTTON_MAPPING.keys()
                is_dpad_event: bool = any(key == code for (key, _) in _DPAD_MAPPING.keys())

                if not is_button_event and not is_dpad_event: continue

                yield {
                    'name': (
                        _BUTTON_MAPPING[code] if is_button_event
                        else _DPAD_MAPPING[(code, value)]
                    ),
                    'released': value == 0
                }
        except OSError:
            gamepad.close()


    # helper methods below

    def _is_dpad_release(self, button: str) -> bool:
        return button in (
            GamepadButtons.DPAD_X.value,
            GamepadButtons.DPAD_Y.value,
        )


    def _resolve_dpad_buttons_to_release(self, button: str) -> str | None:
        if button == GamepadButtons.DPAD_Y.value:
            dpad_up: str = GamepadButtons.DPAD_UP.value
            dpad_down: str = GamepadButtons.DPAD_DOWN.value

            if dpad_up in self._pressed_buttons: return dpad_up
            if dpad_down in self._pressed_buttons: return dpad_down

        if button == GamepadButtons.DPAD_X.value:
            dpad_left: str = GamepadButtons.DPAD_LEFT.value
            dpad_right: str = GamepadButtons.DPAD_RIGHT.value

            if dpad_left in self._pressed_buttons: return dpad_left
            if dpad_right in self._pressed_buttons: return dpad_right
        return None


    def _resolve_linux_event_value(self, code: int, value: int) -> int | float:
        if ecodes.ABS_Z == code or ecodes.ABS_RZ == code:
            return value / 255
        return value
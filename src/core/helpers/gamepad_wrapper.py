from enum import Enum
from typing import Generator

from infrastructure.config import Metadata

class GAMEPAD_BUTTONS(str, Enum):
    BTN_NORTH = 'BTN_NORTH'
    BTN_EAST = 'BTN_EAST'
    BTN_SOUTH = 'BTN_SOUTH'
    BTN_WEST = 'BTN_WEST'
    BTN_START = 'BTN_START'
    BTN_SELECT = 'BTN_SELECT'
    BTN_THUMB_L = 'BTN_THUMB_L'
    BTN_THUMB_R = 'BTN_THUMB_R'
    BUMPER_L = 'BUMPER_L'
    BUMPER_R = 'BUMPER_R'
    TRIGGER_L = 'TRIGGER_L'
    TRIGGER_R = 'TRIGGER_R'
    DPAD_UP = 'DPAD_UP'
    DPAD_DOWN = 'DPAD_DOWN'
    DPAD_LEFT = 'DPAD_LEFT'
    DPAD_RIGHT = 'DPAD_RIGHT'

def get_next_event(): pass

if Metadata.OS_IS_WINDOWS:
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

    _BUTTON_MAPPING: dict[int, str] = {
        BUTTON_Y: GAMEPAD_BUTTONS.BTN_NORTH.value,
        BUTTON_B: GAMEPAD_BUTTONS.BTN_EAST.value,
        BUTTON_A: GAMEPAD_BUTTONS.BTN_SOUTH.value,
        BUTTON_X: GAMEPAD_BUTTONS.BTN_WEST.value,
        BUTTON_START: GAMEPAD_BUTTONS.BTN_START.value,
        BUTTON_BACK: GAMEPAD_BUTTONS.BTN_SELECT.value,
        BUTTON_LEFT_THUMB: GAMEPAD_BUTTONS.BTN_THUMB_L.value,
        BUTTON_RIGHT_THUMB: GAMEPAD_BUTTONS.BTN_THUMB_R.value,
        BUTTON_LEFT_SHOULDER: GAMEPAD_BUTTONS.BUMPER_L.value,
        BUTTON_RIGHT_SHOULDER: GAMEPAD_BUTTONS.BUMPER_R.value,
        BUTTON_DPAD_UP: GAMEPAD_BUTTONS.DPAD_UP.value,
        BUTTON_DPAD_DOWN: GAMEPAD_BUTTONS.DPAD_DOWN.value,
        BUTTON_DPAD_LEFT: GAMEPAD_BUTTONS.DPAD_LEFT.value,
        BUTTON_DPAD_RIGHT: GAMEPAD_BUTTONS.DPAD_RIGHT.value,
    }

    _TRIGGER_MAPPING: dict[int, str] = {
        LEFT: GAMEPAD_BUTTONS.TRIGGER_L.value,
        RIGHT: GAMEPAD_BUTTONS.TRIGGER_R.value,
    }


    def get_next_event() -> Generator[dict] | None:
        # Delegation method is required to be able to return a generator or none
        gamepad_connected: bool = any(gamepad for gamepad in get_connected())

        if not gamepad_connected: return
        return _get_next_win_event()


    def _get_next_win_event() -> Generator[dict]:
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

elif Metadata.OS_IS_LINUX:
    from evdev import InputDevice, list_devices, ecodes

    _BUTTON_MAPPING: dict[int, str] = {
        ecodes.BTN_NORTH: GAMEPAD_BUTTONS.BTN_WEST.value,
        ecodes.BTN_EAST: GAMEPAD_BUTTONS.BTN_EAST.value,
        ecodes.BTN_SOUTH: GAMEPAD_BUTTONS.BTN_SOUTH.value,
        ecodes.BTN_WEST: GAMEPAD_BUTTONS.BTN_NORTH.value,
        ecodes.BTN_START: GAMEPAD_BUTTONS.BTN_START.value,
        ecodes.BTN_SELECT: GAMEPAD_BUTTONS.BTN_SELECT.value,
        ecodes.BTN_MODE: 'BTN_MODE',
        ecodes.BTN_THUMBL: GAMEPAD_BUTTONS.BTN_THUMB_L.value,
        ecodes.BTN_THUMBR: GAMEPAD_BUTTONS.BTN_THUMB_R.value,
        ecodes.BTN_TL: GAMEPAD_BUTTONS.BUMPER_L.value,
        ecodes.BTN_TR: GAMEPAD_BUTTONS.BUMPER_R.value,
        ecodes.ABS_Z: GAMEPAD_BUTTONS.TRIGGER_L.value,
        ecodes.ABS_RZ: GAMEPAD_BUTTONS.TRIGGER_R.value,
    }

    _DPAD_MAPPING: dict[tuple[int, int], str] = {
        # pressed
        (ecodes.ABS_HAT0Y, -1): GAMEPAD_BUTTONS.DPAD_UP.value,
        (ecodes.ABS_HAT0Y, 1): GAMEPAD_BUTTONS.DPAD_DOWN.value,
        (ecodes.ABS_HAT0X, -1): GAMEPAD_BUTTONS.DPAD_LEFT.value, 
        (ecodes.ABS_HAT0X, 1): GAMEPAD_BUTTONS.DPAD_RIGHT.value,

        # released
        (ecodes.ABS_HAT0X, 0): 'DPAD_X',
        (ecodes.ABS_HAT0Y, 0): 'DPAD_Y',
    }


    def get_next_event() -> Generator[dict] | None:
        # Delegation method is required to be able to return a generator or none
        gamepad: InputDevice | None = _get_gamepad()

        if not gamepad: return
        return _get_next_linux_event(gamepad)


    def _get_gamepad() -> InputDevice | None:
        devices: list[InputDevice] = [InputDevice(path) for path in list_devices()]
                    
        for device in devices:
            cap: dict[int, list[int]] = device.capabilities()
            
            if ecodes.BTN_GAMEPAD in cap.get(ecodes.EV_KEY, []):
                return device
        return None


    def _get_next_linux_event(gamepad: InputDevice) -> Generator[dict, None]:
        try:
            for event in gamepad.read_loop():
                is_key_event: bool = event.type == ecodes.EV_KEY
                is_abs_event: bool = event.type == ecodes.EV_ABS

                if not is_key_event and not is_abs_event: continue

                code: int = event.code
                value: int | float = _resolve_linux_event_value(code, event.value)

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
            print('Gamepad disconnected')


    def _resolve_linux_event_value(code: int, value: int) -> int | float:
        if ecodes.ABS_Z == code or ecodes.ABS_RZ == code:
            return value / 255
        return value
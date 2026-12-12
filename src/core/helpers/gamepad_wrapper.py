from typing import Generator

from infrastructure.config import Metadata

if Metadata.OS_IS_WINDOWS:
    pass
elif Metadata.OS_IS_LINUX:
    from evdev import InputDevice, list_devices, ecodes

_BUTTON_MAPPING: dict[int, str] = {
    ecodes.BTN_NORTH: 'BTN_WEST',
    ecodes.BTN_EAST: 'BTN_EAST',
    ecodes.BTN_SOUTH: 'BTN_SOUTH',
    ecodes.BTN_WEST: 'BTN_NORTH',
    ecodes.BTN_START: 'BTN_START',
    ecodes.BTN_SELECT: 'BTN_SELECT',
    ecodes.BTN_MODE: 'BTN_MODE',
    ecodes.BTN_THUMBL: 'BTN_THUMB_L',
    ecodes.BTN_THUMBR: 'BTN_THUMB_R',
    ecodes.BTN_TL: 'BUMPER_L',
    ecodes.BTN_TR: 'BUMPER_R',
    ecodes.ABS_Z: 'TRIGGER_L',
    ecodes.ABS_RZ: 'TRIGGER_R',
}

_DPAD_MAPPING: dict[tuple[int, int], str] = {
    # pressed
    (ecodes.ABS_HAT0Y, -1): 'DPAD_UP',
    (ecodes.ABS_HAT0Y, 1): 'DPAD_DOWN',
    (ecodes.ABS_HAT0X, -1): 'DPAD_LEFT', 
    (ecodes.ABS_HAT0X, 1): 'DPAD_RIGHT',

    # released
    (ecodes.ABS_HAT0X, 0): 'DPAD_X',
    (ecodes.ABS_HAT0Y, 0): 'DPAD_Y',
}

def _get_gamepad() -> InputDevice | None:
    if Metadata.OS_IS_WINDOWS:
        pass
    elif Metadata.OS_IS_LINUX:
        devices: list[InputDevice] = [InputDevice(path) for path in list_devices()]
        
        for device in devices:
            cap: dict[int, list[int]] = device.capabilities()
            
            if ecodes.BTN_GAMEPAD in cap.get(ecodes.EV_KEY, []):
                return device
        return None
    return None


def get_next_event() -> Generator[dict] | None:
    gamepad: InputDevice = _get_gamepad()

    if not gamepad: return

    if Metadata.OS_IS_WINDOWS:
        pass
    elif Metadata.OS_IS_LINUX:
        return _get_next_linux_event(gamepad)


def _get_next_linux_event(gamepad: InputDevice) -> Generator[dict, None]:
    try:
        for event in gamepad.read_loop():
            is_key_event: bool = event.type == ecodes.EV_KEY
            is_abs_event: bool = event.type == ecodes.EV_ABS

            if not is_key_event and not is_abs_event: continue

            code: int = event.code
            value: int | float = _get_linux_event_value(code, event.value)

            if not value.is_integer():continue

            is_button_event: bool = code in _BUTTON_MAPPING.keys()
            is_dpad_event: bool = any(key == code for (key, _) in _DPAD_MAPPING.keys())

            if not is_button_event and not is_dpad_event: continue

            yield {
                'name': _BUTTON_MAPPING[code] if is_button_event else _DPAD_MAPPING[(code, value)],
                'released': value == 0
            }
    except OSError:
        print('Gamepad disconnected')


# helper methods below

def _get_linux_event_value(code: int, value: int) -> int | float:
    if ecodes.ABS_Z == code or ecodes.ABS_RZ == code:
        return value / 255
    return value
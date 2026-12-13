from typing import Generator

from time import sleep

from .helpers import new_gamepad_instance
from infrastructure.interfaces import IGamepad

def get_headless_test_output() -> None:
    gamepad: IGamepad | None = new_gamepad_instance()

    if not gamepad: return

    event: Generator[dict] | None = gamepad.get_next_event()

    if not event: return

    while True:
        try:
            event_data: dict = next(event)

            button: str = event_data['name']
            released: bool = event_data['released']

            pressed_buttons = gamepad.get_pressed_buttons(button, released)
        except StopIteration:
            return
        print(pressed_buttons)
        sleep(0.05)






































"""from infrastructure.config import Metadata

if Metadata.OS_IS_LINUX:
    from evdev import InputDevice, list_devices, ecodes
elif Metadata.OS_IS_WINDOWS:
    pass

type _Gamepad = InputDevice

def _get_gamepad() -> _Gamepad | None:
    if Metadata.OS_IS_LINUX:
        devices = [InputDevice(path) for path in list_devices()]
        
        for device in devices:
            cap: dict[int, list[int | tuple]] = device.capabilities()
            
            if ecodes.BTN_DPAD_UP in cap.get(ecodes.EV_KEY):
                return device
        return

def get_headless_test_output() -> None:
    gamepad: _Gamepad 
    
    #for device in devices:
    #    print(device.path, device.name, device.phys)
from time import sleep

from pygame.joystick import init, get_count, Joystick, JoystickType
from pygame import JOYBUTTONDOWN, JOYBUTTONUP

buttonMapping: dict[int, str] = {
    0: '...',
    1: '...',
    2: '...',
    3: '...',
    4: '...',
    5: '...',
    6: '...',
    7: '...',
    8: '...',
    9: '...',
    10: '...',
    11: '...',
    12: '...',
}

def get_headless_test_output() -> None:
    init()
    
    if (get_count() <= 0):
        return print('No gamepad connected')
    
    gamepad: JoystickType = Joystick(0)
    
    while True:
        if (JOYBUTTONDOWN):
            print(gamepad.get_button(JOYBUTTONDOWN))
        
        sleep(100)
    
    gamepad: JoystickType = Joystick(0)
    print(f"NumAxis {gamepad.get_numaxes()}")
    #print(f'Axis {gamepad.get_axis()}')
    print(f'NumBalls {gamepad.get_numballs()}')
    #print(f'Ball {gamepad.get_ball()}')
    print(f'NumButtons {gamepad.get_numbuttons()}')
    #print(f'Button {gamepad.get_button()}')
    print(f'NumHats {gamepad.get_numhats()}')
    #print(f'Hat {gamepad.get_hat()}')"""
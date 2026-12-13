from infrastructure.config import Metadata
from infrastructure.interfaces import IGamepad

def new_gamepad_instance() -> IGamepad | None:
    if Metadata.OS_IS_WINDOWS:
        from .gamepad_win import GamepadWindows
        return GamepadWindows()

    if Metadata.OS_IS_LINUX:
        from .gamepad_linux import GamepadLinux
        return GamepadLinux()
    return None
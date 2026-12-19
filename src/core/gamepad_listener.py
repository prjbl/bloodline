from threading import Thread
from typing import Generator

from time import sleep

from .counter import Counter
from .helpers import new_gamepad_instance
from .timer import Timer
from infrastructure import MessageHub
from infrastructure.config import GamepadButtons
from infrastructure.interfaces import IGamepad

# Hard coded dummy value for now
COUNTER_INC: set[str] = { GamepadButtons.BUMPER_L, GamepadButtons.BUMPER_R, GamepadButtons.DPAD_UP }
COUNTER_DEC: set[str] = { GamepadButtons.BUMPER_L, GamepadButtons.BUMPER_R, GamepadButtons.DPAD_DOWN }
TIMER_START: set[str] = { GamepadButtons.BUMPER_L, GamepadButtons.BUMPER_R, GamepadButtons.DPAD_LEFT }
TIMER_PAUSE: set[str] = { GamepadButtons.BUMPER_L, GamepadButtons.BUMPER_R, GamepadButtons.DPAD_RIGHT }

class GamepadListener:

    def __init__(self, counter: Counter, timer: Timer, delay: float = 0.05):
        self._counter = counter
        self._timer = timer
        self._delay = delay

        self._loop_running: bool = False
        self._worker_thread: Thread | None = None

        self._msg_provider: MessageHub = MessageHub()


    def start(self) -> None:
        gamepad: IGamepad | None = new_gamepad_instance()
        if not gamepad: return

        event: Generator[dict] | None = gamepad.get_next_event()
        if not event: return

        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._worker_thread = Thread(
                target=self._on_event,
                args=(gamepad, event),
                daemon=True
            )
            self._worker_thread.start()
            self._msg_provider.invoke('The gamepad listener started in a separate thread', 'normal')
            return

        self._msg_provider.invoke('The gamepad listener is already running', 'warning')


    def _on_event(self, gamepad: IGamepad, event: Generator[dict]) -> None:
        self._loop_running = True

        while True:
            try:
                event_data: dict = next(event)

                button: str = event_data['name']
                released: bool = event_data['released']

                pressed_buttons: set[str] = gamepad.get_pressed_buttons(button, released)

                if not self._loop_running:
                    return

                if pressed_buttons == COUNTER_INC:
                    self._counter.increase()
                elif pressed_buttons == COUNTER_DEC:
                    self._counter.decrease()
                elif pressed_buttons == TIMER_START:
                    self._timer.start()
                elif pressed_buttons == TIMER_PAUSE:
                    self._timer.toggle_pause()
            except StopIteration:
                return
            sleep(self._delay)


    def stop(self) -> None:
        self._loop_running = False

from logging import getLogger
from threading import Thread
from typing import Callable, Set

from pynput.keyboard import Listener, Key, KeyCode

from .counter import Counter
from .gamepad_listener import GamepadListener
from .hotkey_manager import HotkeyManager
from .timer import Timer
from infrastructure import MessageHub, SettingsManager
from infrastructure.config import HotkeyNames
from infrastructure.interfaces import IOverlay

class KeyListener:
    
    def __init__(
        self,
        hk_manager: HotkeyManager,
        counter: Counter,
        timer: Timer,
        gamepad_listener: GamepadListener,
        overlay: IOverlay,
        shared_cmd_context: dict,
        enable_thread_commands: Callable[[], None],
        disable_thread_commands: Callable[[], None]
    ):
        self._hk_manager: HotkeyManager = hk_manager
        self._counter: Counter = counter
        self._timer: Timer = timer
        self._gamepad_listener: GamepadListener = gamepad_listener
        self._overlay: IOverlay = overlay
        self._shared_cmd_context: dict = shared_cmd_context
        self._enable_thread_commands: Callable[[], None] = enable_thread_commands
        self._disable_thread_commands: Callable[[], None] = disable_thread_commands
        
        self._msg_provider: MessageHub = MessageHub()
        self._settings_manager: SettingsManager = SettingsManager()
        self._key_listener: Listener | None = None
        self._listener_thread: Thread | None = None
        
        self._helper_keys: Set[str] = {str(Key.shift_l), str(Key.shift_r)}
    
    
    def link_autosave_callback(self, autosave_stats_method: Callable[[], None]) -> None:
        self._autosave_stats: Callable[[], None] = autosave_stats_method
    
    
    def start_key_listener(self) -> None:
        self._start_listener(
            target_method=self._on_key_listener,
            start_msg="A key listener started in a separate thread"
        )
    
    
    def _on_key_listener(self) -> None:
        self._disable_thread_commands()
        self._shared_cmd_context["tracking_active"] = True
        self._on_start_listener(on_press_method=self._on_press)

        self._gamepad_listener.stop()
        self._overlay.destroy_instance()
        self._timer.check_timer_stopped()
        self._shared_cmd_context["tracking_active"] = False
        self._enable_thread_commands()
        
        if self._settings_manager.get_autosave():
            self._autosave_stats()
            return
        
        self._msg_provider.invoke("Make sure to save the data using the 'stats save' command", "note")
    
    
    def _on_press(self, key: Key | KeyCode) -> bool | None:
        dict_of_hotkeys: dict = self._hk_manager.get_current_hotkeys()
        
        try:
            if self._equals_hotkey(key, HotkeyNames.LISTENER_END, dict_of_hotkeys):
                return False # false stops the with statement
            elif self._equals_hotkey(key, HotkeyNames.COUNTER_INC, dict_of_hotkeys):
                self._counter.increase()
            elif self._equals_hotkey(key, HotkeyNames.COUNTER_DEC, dict_of_hotkeys):
                self._counter.decrease()
            elif self._equals_hotkey(key, HotkeyNames.COUNTER_RESET, dict_of_hotkeys):
                self._counter.reset()
            elif self._equals_hotkey(key, HotkeyNames.TIMER_START, dict_of_hotkeys):
                self._timer.start()
            elif self._equals_hotkey(key, HotkeyNames.TIMER_PAUSE, dict_of_hotkeys):
                self._timer.toggle_pause()
            elif self._equals_hotkey(key, HotkeyNames.TIMER_STOP, dict_of_hotkeys):
                self._timer.stop()
            elif self._equals_hotkey(key, HotkeyNames.TIMER_RESET, dict_of_hotkeys):
                self._timer.reset()
        except AttributeError as e:
            cleaned_key_input: str = str(key).replace("'", "")
            self._msg_provider.invoke(
                f"An unexpected error occurred while pressing the key \"{cleaned_key_input}\".\n"
                f"Exception: {e}", "error")
            getLogger(__name__).exception(f"Key press handling failed (\"{cleaned_key_input}\")")
    
    
    # keybind change methods below
    
    def start_hotkey_config_listener(self) -> None:
        self._start_listener(
            target_method=self._on_hotkey_config_listener,
            start_msg=(
                "A key listener started in a separate thread\n"
                "Press a key to change the keybind of the selected hotkey <...>"
            )
        )
    
    
    def _on_hotkey_config_listener(self) -> None:
        self._on_start_listener(on_press_method=self._on_change_keybind)
    
    
    def _on_change_keybind(self, key: Key | KeyCode) -> bool | None:
        dict_of_hotkeys: dict = self._hk_manager.get_current_hotkeys()
        cleaned_key_input: str = str(key).replace("'", "")
        
        if self._check_helper_keys(cleaned_key_input):
            return
        
        self._msg_provider.invoke(cleaned_key_input, "request")
        
        for keybind in dict_of_hotkeys.values():
            if cleaned_key_input == keybind:
                self._msg_provider.invoke(f"The keybind \"{cleaned_key_input}\" is already assigned to a hotkey. Make sure to select another key and try again", "invalid")
                return False
        
        self._hk_manager.set_new_keybind(self._hotkey, cleaned_key_input)
        self._msg_provider.invoke(f"The keybind was successfully changed to \"{cleaned_key_input}\"", "success")
        return False
    
    
    # helper methods below
    
    def _start_listener(self, target_method: Callable[..., bool | None], start_msg: str) -> None:
        if self._listener_thread is None or not self._listener_thread.is_alive():
            self._listener_thread = Thread(target=target_method, daemon=True)
            self._listener_thread.start()
            self._msg_provider.invoke(start_msg, "normal")
            return
        
        self._msg_provider.invoke("The key listener is already running", "warning")
    
    
    def _on_start_listener(self, on_press_method: Callable[..., bool | None]) -> None:
        with Listener(on_press=on_press_method) as self._key_listener:
            self._key_listener.join()
        self._msg_provider.invoke("The key listener was stopped", "normal")
    
    
    @staticmethod
    def _equals_hotkey(key: Key | KeyCode, hotkey: str, dict_of_hotkeys: dict) -> bool:
        cleaned_key_input: str = str(key).replace("'", "")
        return cleaned_key_input == dict_of_hotkeys.get(hotkey)
    
    
    def set_new_keybind(self, hotkey: str) -> None:
        self._hotkey: str = hotkey
    
    
    def _check_helper_keys(self, cleaned_key_input: str) -> bool:
        if cleaned_key_input in self._helper_keys:
            return True
        return False
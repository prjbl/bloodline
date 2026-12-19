from pathlib import Path
from re import compile, fullmatch, Match, IGNORECASE
from typing import List

from ..counter import Counter
from ..gamepad_listener import GamepadListener
from ..hotkey_manager import HotkeyManager
from ..key_listener import KeyListener
from ..save_file import SaveFile
from ..timer import Timer
from infrastructure import MessageHub, SettingsManager
from infrastructure.interfaces import IConsole, IOverlay, IThemeManager, IWindowManager

class BaseCommand:
    
    def __init__(self, instances: dict):
        self._shared_context: dict = instances["shared_cmd_context"]
        
        self._console: IConsole = instances["console"]
        self._overlay: IOverlay = instances["overlay"]
        self._theme_manager: IThemeManager = instances["theme_manager"]
        self._window_manager: IWindowManager = instances["window_manager"]
        self._hk_manager: HotkeyManager = instances["hk_manager"]
        self._counter: Counter = instances["counter"]
        self._timer: Timer = instances["timer"]
        self._key_listener: KeyListener = instances["key_listener"]
        self._gamepad_listener: GamepadListener = instances['gamepad_listener']
        self._save_file: SaveFile = instances["save_file"]
        
        self._msg_provider: MessageHub = MessageHub()
        self._settings_manager: SettingsManager = SettingsManager()


class BaseInterceptCommand(BaseCommand):
    
    def __init__(self, instances: dict):
        super().__init__(instances)
        
        self._current_step: int = 0
        self._console_input: str = ""
    
    
    def set_console_input(self, console_input: str) -> None:
        self._console_input = console_input
    
    
    def increase_step_count(self) -> None:
        self._current_step += 1
    
    
    def reset_step_count(self) -> None:
        self._current_step = 0
    
    
    def _get_input_pattern_result(self, pattern_type: str) -> List[str]:
        valid_input_pattern: str = ""
        
        if pattern_type == "single":
            valid_input_pattern = compile(r"\"([^\"]+)\"$")
        elif pattern_type == "double":
            valid_input_pattern = compile(r"\"([^\"]+)\", \"([^\"]+)\"$")
        elif pattern_type == "single_single":
            valid_input_pattern = compile(r"\"([^\"]+)\" -> \"([^\"]+)\"$")
        elif pattern_type == "single_double":
            valid_input_pattern = compile(r"\"([^\"]+)\" -> \"([^\"]+)\", \"([^\"]+)\"$")
        elif pattern_type == "double_single":
            valid_input_pattern = compile(r"\"([^\"]+)\", \"([^\"]+)\" -> \"([^\"]+)\"$")
        elif pattern_type == "double_double":
            valid_input_pattern = compile(r"\"([^\"]+)\", \"([^\"]+)\" \+ \"([^\"]+)\", \"([^\"]+)\"$")
        elif pattern_type == "yes_no":
            valid_input_pattern = compile(r"((?:y(?:es)?)|(?:n(?:o)?))", IGNORECASE) # ?: ignores group so only one group is returning
        
        result: Match | None = fullmatch(valid_input_pattern, self._console_input)
        
        if result is None:
            self._msg_provider.invoke("The input does not match the pattern. Make sure to correct the pattern and try again", "invalid")
            return []
        return list(map(str, result.groups()))
    
    
    @staticmethod
    def _check_yes_confirmation(decision: str) -> bool:
        return decision.casefold() == "y" or decision.casefold() == "yes"
    
    
    def _process_override_protection(self, context: dict, current_step: int) -> bool | None:
        dst_file_path: Path = Path(context["dst_file_path"])
        
        if current_step < 1 or not dst_file_path.exists():
            return False
        
        if current_step == 1 and dst_file_path.exists():
            self._msg_provider.invoke(f"The file '{context["file_name"]}' already exists in the target directory", "warning")
            self._msg_provider.invoke("Please enter <y[es]|n[o]> whether the file should be overwritten or not <...>", "normal")
            return True
        
        pattern_result: List[str] = self._get_input_pattern_result("yes_no")
        
        if not pattern_result:
            return None
        
        decision: str = pattern_result[0]
        if not self._check_yes_confirmation(decision):
            self._msg_provider.invoke("The data export is being aborted", "normal")
            return None
        return False
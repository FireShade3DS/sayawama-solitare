"""Save file management for win tracking."""

import os
import json
from typing import Optional
import arcade


class SaveManager:
    """Manages persistent save data (wins count)"""

    def __init__(self, save_file: str):
        """Initialize save manager with path to save file"""
        self.save_file = save_file
        self.wins_count = 0
        self.wins_text: Optional[arcade.Text] = None
        self.load_wins()

    def load_wins(self) -> None:
        """Load wins count from save file."""
        try:
            if os.path.exists(self.save_file):
                with open(self.save_file, "r") as f:
                    data = json.load(f)
                    self.wins_count = int(data.get("wins", 0))
        except Exception as e:
            print(f"Could not load wins: {e}")

        self._update_wins_text()

    def save_wins(self) -> None:
        """Save wins count to save file."""
        try:
            with open(self.save_file, "w") as f:
                json.dump({"wins": self.wins_count}, f)
        except Exception as e:
            print(f"Could not save wins: {e}")

        self._update_wins_text()

    def _update_wins_text(self) -> None:
        """Update the pre-rendered wins text object"""
        from resources.code.constants import SCREEN_WIDTH, SCREEN_HEIGHT

        self.wins_text = arcade.Text(
            f"Wins: {self.wins_count}",
            SCREEN_WIDTH - 10,
            SCREEN_HEIGHT - 10,
            arcade.color.WHITE,
            12,
            anchor_x="right",
            anchor_y="top",
        )

    def increment_wins(self) -> None:
        """Increment wins and persist to disk"""
        self.wins_count += 1
        self.save_wins()

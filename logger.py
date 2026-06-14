"""
Логирование действий пользователей (расширение 5).
Записывает в файл logs/actions.log
"""

import logging
import os
from datetime import datetime

os.makedirs("logs", exist_ok=True)

file_handler = logging.FileHandler("logs/actions.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(
    logging.Formatter("%(asctime)s | USER:%(message)s")
)

action_logger = logging.getLogger("actions")
action_logger.setLevel(logging.INFO)
action_logger.addHandler(file_handler)
action_logger.propagate = False


def log_action(user_id: int, action: str) -> None:
    """Записать действие пользователя в лог-файл."""
    action_logger.info(f"{user_id} | {action}")

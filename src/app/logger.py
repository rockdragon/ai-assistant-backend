from datetime import datetime, timedelta, time
from loguru import logger
from src.app.constants import Constants


class Rotator:
    def __init__(self, size, at):
        self._size = size
        now = datetime.now()
        today_at_time = now.replace(hour=at.hour, minute=at.minute, second=at.second)
        if now >= today_at_time:
            # the current time is already past the target time so it would rotate already
            # add one day to prevent an immediate rotation
            self._next_rotate = today_at_time + timedelta(days=1)
        else:
            self._next_rotate = today_at_time

    def should_rotate(self, message, file):
        file.seek(0, 2)
        if file.tell() + len(message) > self._size:
            return True
        if message.record["time"].timestamp() > self._next_rotate.timestamp():
            self._next_rotate += timedelta(days=1)
            return True
        return False


rotator = Rotator(1*Constants.MB, time(12, 0, 0))
# set loguru
logger.add("logs/app.log", rotation=rotator.should_rotate, retention="7 days", encoding="utf-8", level="INFO")

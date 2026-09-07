from enum import Enum


class JarvisState(str, Enum):
    OFFLINE = "offline"
    IDLE = "idle"
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    EXECUTING = "executing"
    STANDBY = "standby"
    MUTED = "muted"
    ERROR = "error"

from .ai_provider import FCCProvider
from .memory import MemoryStore
from .state import JarvisState


class JarvisOrchestrator:
    def __init__(self):
        self.state = JarvisState.IDLE
        self.provider = FCCProvider()
        self.memory = MemoryStore()

    def status(self):
        return {
            "state": self.state.value,
            "provider": self.provider.health(),
        }

    def chat(self, message):
        self.state = JarvisState.THINKING
        self.memory.save_message("user", message)

        result = self.provider.chat(message)

        if result.get("ok"):
            self.memory.save_message("assistant", result["message"])

        self.state = JarvisState.IDLE
        return result

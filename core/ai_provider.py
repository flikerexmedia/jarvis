import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from .config import FCC_BASE_URL


class FCCProvider:
    def __init__(self, base_url=FCC_BASE_URL):
        self.base_url = base_url.rstrip("/")

    def health(self):
        try:
            with urlopen(self.base_url, timeout=5) as response:
                return {
                    "online": response.status == 200,
                    "status_code": response.status,
                }
        except (URLError, HTTPError, TimeoutError) as error:
            return {"online": False, "error": str(error)}

    def chat(self, message):
        return {
            "ok": False,
            "message": "FCC provider adapter is ready, but its exact chat API still needs to be connected.",
            "received": message,
        }

class PluginRegistry:
    def __init__(self):
        self.plugins = {
            "system_status": {
                "id": "system_status",
                "name": "System Status",
                "version": "0.1.0",
                "enabled": True,
                "permissions": ["read_only"],
            }
        }

    def list_plugins(self):
        return list(self.plugins.values())

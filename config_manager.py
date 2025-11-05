# Configuration Manager for MQTT Twitter-like Pub-Sub System

import json
import os
import argparse
from typing import Dict, Any

class ConfigManager:
    """Manages configuration settings for the MQTT Twitter system."""
    
    def __init__(self, config_file: str = "mqtt_config.json"):
        """Initialize configuration manager."""
        self.config_file = config_file
        self.config = self._load_default_config()
        self._load_config_file()
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default configuration values."""
        return {
            "broker": {
                "host": "test.mosquitto.org",
                "port": 1883,
                "keepalive": 60,
                "qos": 0,
                "connection_timeout": 10
            },
            "reconnection": {
                "delay_min": 1,
                "delay_max": 60
            },
            "gui": {
                "window_width": 500,
                "window_height": 400,
                "message_history_limit": 100
            },
            "limits": {
                "max_message_length": 280,
                "max_username_length": 50,
                "max_hashtag_length": 50
            }
        }
    
    def _load_config_file(self):
        """Load configuration from JSON file if it exists."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    file_config = json.load(f)
                    self._merge_config(self.config, file_config)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load config file {self.config_file}: {e}")
                print("Using default configuration.")
    
    def _merge_config(self, default: Dict[str, Any], override: Dict[str, Any]):
        """Recursively merge configuration dictionaries."""
        for key, value in override.items():
            if key in default and isinstance(default[key], dict) and isinstance(value, dict):
                self._merge_config(default[key], value)
            else:
                default[key] = value
    
    def get(self, section: str, key: str = None):
        """Get configuration value."""
        if key is None:
            return self.config.get(section, {})
        return self.config.get(section, {}).get(key)
    
    def set(self, section: str, key: str, value: Any):
        """Set configuration value."""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value
    
    def save_config(self):
        """Save current configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=4)
        except IOError as e:
            print(f"Error saving config file: {e}")
    
    def test_broker_connection(self, host: str = None, port: int = None) -> bool:
        """Test connection to MQTT broker."""
        import socket
        
        test_host = host or self.get("broker", "host")
        test_port = port or self.get("broker", "port")
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((test_host, test_port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def parse_command_line_args(self):
        """Parse command line arguments and update configuration."""
        parser = argparse.ArgumentParser(description="MQTT Twitter-like Pub-Sub System")
        parser.add_argument("--broker-host", help="MQTT broker hostname")
        parser.add_argument("--broker-port", type=int, help="MQTT broker port")
        parser.add_argument("--config", help="Configuration file path")
        
        args = parser.parse_args()
        
        if args.config:
            self.config_file = args.config
            self._load_config_file()
        
        if args.broker_host:
            self.set("broker", "host", args.broker_host)
        
        if args.broker_port:
            self.set("broker", "port", args.broker_port)
        
        return args

# Global configuration instance
config_manager = ConfigManager()

# Backward compatibility - expose config values as module-level constants
MQTT_BROKER_HOST = config_manager.get("broker", "host")
MQTT_BROKER_PORT = config_manager.get("broker", "port")
MQTT_KEEPALIVE = config_manager.get("broker", "keepalive")
MQTT_QOS = config_manager.get("broker", "qos")
CONNECTION_TIMEOUT = config_manager.get("broker", "connection_timeout")

RECONNECT_DELAY_MIN = config_manager.get("reconnection", "delay_min")
RECONNECT_DELAY_MAX = config_manager.get("reconnection", "delay_max")

WINDOW_WIDTH = config_manager.get("gui", "window_width")
WINDOW_HEIGHT = config_manager.get("gui", "window_height")
MESSAGE_HISTORY_LIMIT = config_manager.get("gui", "message_history_limit")

MAX_MESSAGE_LENGTH = config_manager.get("limits", "max_message_length")
MAX_USERNAME_LENGTH = config_manager.get("limits", "max_username_length")
MAX_HASHTAG_LENGTH = config_manager.get("limits", "max_hashtag_length")
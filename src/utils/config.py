"""
Configuration Manager
Handles loading and saving application configuration
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import tempfile

class ConfigManager:
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager
        
        Args:
            config_file: Path to configuration file. If None, uses default location.
        """
        self.logger = logging.getLogger(__name__)
        
        if config_file:
            self.config_file = Path(config_file)
        else:
            # Use application directory for config
            app_dir = Path(__file__).parent.parent.parent
            self.config_file = app_dir / "config.json"
            
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if not self.config_file.exists():
            self.logger.info(f"Config file {self.config_file} doesn't exist, creating default")
            return self._create_default_config()
            
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            self.logger.info(f"Loaded configuration from {self.config_file}")
            return config
        except (json.JSONDecodeError, IOError) as e:
            self.logger.error(f"Failed to load config file {self.config_file}: {e}")
            # Backup corrupted config and create new one
            backup_file = self.config_file.with_suffix('.json.backup')
            if self.config_file.exists():
                self.config_file.rename(backup_file)
                self.logger.info(f"Corrupted config backed up to {backup_file}")
            return self._create_default_config()
            
    def _create_default_config(self) -> Dict[str, Any]:
        """Create default configuration"""
        default_config = {
            "connections": {},
            "settings": {
                "dry_run_default": True,
                "confirmation_dialogs": True,
                "log_level": "INFO",
                "auto_save": True,
                "download_paths": [],
                "tags": {
                    "no_hardlinks": "no-hardlinks"
                }
            }
        }
        
        self._save_config(default_config)
        return default_config
        
    def _save_config(self, config: Optional[Dict[str, Any]] = None):
        """Save configuration to file"""
        if config is None:
            config = self.config
            
        try:
            # Create directory if it doesn't exist
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Write to temporary file first, then rename (atomic operation)
            temp_file = self.config_file.with_suffix('.json.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
                
            # Atomic rename
            temp_file.replace(self.config_file)
            self.logger.debug(f"Configuration saved to {self.config_file}")
            
        except (IOError, OSError) as e:
            self.logger.error(f"Failed to save configuration: {e}")
            
    def get_connections(self) -> Dict[str, Dict[str, str]]:
        """Get all qBittorrent connections"""
        return self.config.get("connections", {})
        
    def add_connection(self, name: str, connection_config: Dict[str, str]):
        """Add new connection configuration"""
        if "connections" not in self.config:
            self.config["connections"] = {}
            
        self.config["connections"][name] = connection_config
        self._save_config()
        self.logger.info(f"Added connection '{name}'")
        
    def remove_connection(self, name: str):
        """Remove connection configuration"""
        if name in self.config.get("connections", {}):
            del self.config["connections"][name]
            self._save_config()
            self.logger.info(f"Removed connection '{name}'")
            
    def update_connection(self, name: str, connection_config: Dict[str, str]):
        """Update existing connection configuration"""
        if "connections" not in self.config:
            self.config["connections"] = {}
            
        self.config["connections"][name] = connection_config
        self._save_config()
        self.logger.info(f"Updated connection '{name}'")
        
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get application setting"""
        return self.config.get("settings", {}).get(key, default)
        
    def set_setting(self, key: str, value: Any):
        """Set application setting"""
        if "settings" not in self.config:
            self.config["settings"] = {}
            
        self.config["settings"][key] = value
        if self.get_setting("auto_save", True):
            self._save_config()
            
    def get_download_paths(self) -> List[str]:
        """Get configured download paths"""
        return self.get_setting("download_paths", [])
        
    def add_download_path(self, path: str):
        """Add download path"""
        paths = self.get_download_paths()
        if path not in paths:
            paths.append(path)
            self.set_setting("download_paths", paths)
            
    def remove_download_path(self, path: str):
        """Remove download path"""
        paths = self.get_download_paths()
        if path in paths:
            paths.remove(path)
            self.set_setting("download_paths", paths)
            
    def get_tag_config(self) -> Dict[str, str]:
        """Get tag configuration"""
        return self.get_setting("tags", {"no_hardlinks": "no-hardlinks"})
        
    def export_config(self, export_file: str):
        """Export configuration to file"""
        try:
            export_path = Path(export_file)
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Configuration exported to {export_path}")
        except (IOError, OSError) as e:
            self.logger.error(f"Failed to export configuration: {e}")
            
    def import_config(self, import_file: str):
        """Import configuration from file"""
        try:
            import_path = Path(import_file)
            with open(import_path, 'r', encoding='utf-8') as f:
                imported_config = json.load(f)
                
            # Validate basic structure
            if not isinstance(imported_config, dict):
                raise ValueError("Invalid configuration format")
                
            # Merge with existing config
            self.config.update(imported_config)
            self._save_config()
            self.logger.info(f"Configuration imported from {import_path}")
            
        except (json.JSONDecodeError, IOError, ValueError) as e:
            self.logger.error(f"Failed to import configuration: {e}")
            
    def reset_to_defaults(self):
        """Reset configuration to defaults"""
        self.config = self._create_default_config()
        self.logger.info("Configuration reset to defaults")
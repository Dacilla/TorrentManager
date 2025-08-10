#!/usr/bin/env python3
"""
TorrentManager - Main application entry point
A GUI application for managing qBittorrent instances and media files
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
import threading
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from gui.main_window import MainWindow
from utils.config import ConfigManager
from utils.logging_config import setup_logging

def main():
    """Main application entry point"""
    # Setup logging
    setup_logging()
    
    # Initialize configuration
    config_manager = ConfigManager()
    
    # Create main window
    root = tk.Tk()
    app = MainWindow(root, config_manager)
    
    # Start the application
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print("Application interrupted by user")
    except Exception as e:
        messagebox.showerror("Fatal Error", f"An unexpected error occurred: {str(e)}")
    finally:
        # Cleanup
        if hasattr(app, 'cleanup'):
            app.cleanup()

if __name__ == "__main__":
    main()
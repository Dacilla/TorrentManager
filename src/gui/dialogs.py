"""
GUI Dialogs
Various dialog windows for user interaction
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Tuple, Dict, List

class ConnectionDialog:
    def __init__(self, parent):
        """Dialog for adding/editing qBittorrent connections"""
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add qBittorrent Connection")
        self.dialog.geometry("400x300")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog on parent
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 50,
            parent.winfo_rooty() + 50
        ))
        
        self.create_widgets()
        self.dialog.wait_window()
        
    def create_widgets(self):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Connection name
        ttk.Label(main_frame, text="Connection Name:").grid(
            row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.name_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.name_var, width=30).grid(
            row=0, column=1, sticky=tk.EW, pady=(0, 5))
            
        # Host
        ttk.Label(main_frame, text="Host/IP:").grid(
            row=1, column=0, sticky=tk.W, pady=(0, 5))
        self.host_var = tk.StringVar(value="localhost")
        ttk.Entry(main_frame, textvariable=self.host_var, width=30).grid(
            row=1, column=1, sticky=tk.EW, pady=(0, 5))
            
        # Port
        ttk.Label(main_frame, text="Port:").grid(
            row=2, column=0, sticky=tk.W, pady=(0, 5))
        self.port_var = tk.StringVar(value="8080")
        ttk.Entry(main_frame, textvariable=self.port_var, width=30).grid(
            row=2, column=1, sticky=tk.EW, pady=(0, 5))
            
        # Username
        ttk.Label(main_frame, text="Username:").grid(
            row=3, column=0, sticky=tk.W, pady=(0, 5))
        self.username_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.username_var, width=30).grid(
            row=3, column=1, sticky=tk.EW, pady=(0, 5))
            
        # Password
        ttk.Label(main_frame, text="Password:").grid(
            row=4, column=0, sticky=tk.W, pady=(0, 5))
        self.password_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.password_var, 
                 width=30, show="*").grid(row=4, column=1, sticky=tk.EW, pady=(0, 5))
                 
        # HTTPS checkbox
        self.https_var = tk.BooleanVar()
        ttk.Checkbutton(main_frame, text="Use HTTPS", 
                       variable=self.https_var).grid(row=5, column=1, 
                                                    sticky=tk.W, pady=(5, 0))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=2, pady=(20, 0))
        
        ttk.Button(button_frame, text="OK", 
                  command=self.on_ok).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", 
                  command=self.on_cancel).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Test Connection", 
                  command=self.test_connection).pack(side=tk.LEFT, padx=(10, 0))
        
        # Configure grid weights
        main_frame.grid_columnconfigure(1, weight=1)
        
        # Focus on name entry
        self.name_var.trace('w', lambda *args: None)
        self.dialog.after(100, lambda: main_frame.children['!entry'].focus())
        
    def validate_input(self) -> bool:
        """Validate user input"""
        if not self.name_var.get().strip():
            messagebox.showerror("Error", "Please enter a connection name")
            return False
            
        if not self.host_var.get().strip():
            messagebox.showerror("Error", "Please enter a host/IP address")
            return False
            
        try:
            port = int(self.port_var.get())
            if not (1 <= port <= 65535):
                raise ValueError()
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid port number (1-65535)")
            return False
            
        if not self.username_var.get().strip():
            messagebox.showerror("Error", "Please enter a username")
            return False
            
        return True
        
    def get_config(self) -> Dict[str, str]:
        """Get connection configuration from form"""
        return {
            'host': self.host_var.get().strip(),
            'port': self.port_var.get().strip(),
            'username': self.username_var.get().strip(),
            'password': self.password_var.get(),
            'use_https': self.https_var.get()
        }
        
    def test_connection(self):
        """Test connection with current settings"""
        if not self.validate_input():
            return
            
        # Import here to avoid circular import
        from core.qbittorrent_manager import QBittorrentManager
        
        try:
            config = self.get_config()
            manager = QBittorrentManager(config)
            
            if manager.test_connection():
                messagebox.showinfo("Success", "Connection successful!")
            else:
                messagebox.showerror("Failed", "Connection failed. Please check your settings.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Connection test failed: {str(e)}")
            
    def on_ok(self):
        """Handle OK button"""
        if self.validate_input():
            name = self.name_var.get().strip()
            config = self.get_config()
            self.result = (name, config)
            self.dialog.destroy()
            
    def on_cancel(self):
        """Handle Cancel button"""
        self.dialog.destroy()


class ConfirmationDialog:
    def __init__(self, parent, title: str, message: str, items: List[str] = None):
        """
        Confirmation dialog with optional item list
        
        Args:
            parent: Parent window
            title: Dialog title
            message: Main message
            items: Optional list of items to display
        """
        self.result = False
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Size dialog based on content
        if items and len(items) > 10:
            self.dialog.geometry("600x500")
        else:
            self.dialog.geometry("500x300")
            
        # Center on parent
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 50,
            parent.winfo_rooty() + 50
        ))
        
        self.create_widgets(message, items)
        self.dialog.wait_window()
        
    def create_widgets(self, message: str, items: List[str]):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Message
        message_label = ttk.Label(main_frame, text=message, wraplength=450)
        message_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Items list if provided
        if items:
            ttk.Label(main_frame, text=f"Items ({len(items)}):").pack(anchor=tk.W)
            
            # Create scrollable listbox
            list_frame = ttk.Frame(main_frame)
            list_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
            
            self.listbox = tk.Listbox(list_frame, height=10)
            scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, 
                                    command=self.listbox.yview)
            self.listbox.configure(yscrollcommand=scrollbar.set)
            
            for item in items:
                self.listbox.insert(tk.END, item)
                
            self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(10, 0))
        
        ttk.Button(button_frame, text="Confirm", 
                  command=self.on_confirm).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", 
                  command=self.on_cancel).pack(side=tk.LEFT)
        
    def on_confirm(self):
        """Handle Confirm button"""
        self.result = True
        self.dialog.destroy()
        
    def on_cancel(self):
        """Handle Cancel button"""
        self.result = False
        self.dialog.destroy()


class ProgressDialog:
    def __init__(self, parent, title: str, message: str):
        """
        Progress dialog for long-running operations
        
        Args:
            parent: Parent window
            title: Dialog title
            message: Progress message
        """
        self.cancelled = False
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("400x150")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center on parent
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 100,
            parent.winfo_rooty() + 100
        ))
        
        # Prevent closing with X button
        self.dialog.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        self.create_widgets(message)
        
    def create_widgets(self, message: str):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Message
        self.message_var = tk.StringVar(value=message)
        ttk.Label(main_frame, textvariable=self.message_var).pack(pady=(0, 10))
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=(0, 10))
        self.progress.start()
        
        # Cancel button
        ttk.Button(main_frame, text="Cancel", 
                  command=self.on_cancel).pack()
                  
    def update_message(self, message: str):
        """Update progress message"""
        self.message_var.set(message)
        self.dialog.update()
        
    def on_cancel(self):
        """Handle cancel button"""
        self.cancelled = True
        
    def close(self):
        """Close the dialog"""
        self.progress.stop()
        self.dialog.destroy()


class SettingsDialog:
    def __init__(self, parent, config_manager):
        """Settings configuration dialog"""
        self.config_manager = config_manager
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Settings")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center on parent
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + 50,
            parent.winfo_rooty() + 50
        ))
        
        self.create_widgets()
        self.load_settings()
        self.dialog.wait_window()
        
    def create_widgets(self):
        """Create settings widgets"""
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # General settings
        general_frame = ttk.Frame(notebook)
        notebook.add(general_frame, text="General")
        self.create_general_settings(general_frame)
        
        # Tags settings
        tags_frame = ttk.Frame(notebook)
        notebook.add(tags_frame, text="Tags")
        self.create_tags_settings(tags_frame)
        
        # Download paths
        paths_frame = ttk.Frame(notebook)
        notebook.add(paths_frame, text="Paths")
        self.create_paths_settings(paths_frame)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="Save", 
                  command=self.save_settings).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Cancel", 
                  command=self.dialog.destroy).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Reset to Defaults", 
                  command=self.reset_defaults).pack(side=tk.LEFT, padx=(10, 0))
                  
    def create_general_settings(self, parent):
        """Create general settings tab"""
        # Dry run default
        self.dry_run_var = tk.BooleanVar()
        ttk.Checkbutton(parent, text="Enable dry run mode by default", 
                       variable=self.dry_run_var).pack(anchor=tk.W, pady=5)
        
        # Confirmation dialogs
        self.confirm_var = tk.BooleanVar()
        ttk.Checkbutton(parent, text="Show confirmation dialogs", 
                       variable=self.confirm_var).pack(anchor=tk.W, pady=5)
        
        # Auto save
        self.auto_save_var = tk.BooleanVar()
        ttk.Checkbutton(parent, text="Auto-save configuration changes", 
                       variable=self.auto_save_var).pack(anchor=tk.W, pady=5)
        
        # Log level
        ttk.Label(parent, text="Log Level:").pack(anchor=tk.W, pady=(10, 0))
        self.log_level_var = tk.StringVar()
        log_combo = ttk.Combobox(parent, textvariable=self.log_level_var,
                               values=["DEBUG", "INFO", "WARNING", "ERROR"],
                               state="readonly")
        log_combo.pack(anchor=tk.W, pady=5)
        
    def create_tags_settings(self, parent):
        """Create tags settings tab"""
        ttk.Label(parent, text="Default Tags:").pack(anchor=tk.W, pady=(0, 5))
        
        # No hardlinks tag
        ttk.Label(parent, text="No hardlinks tag:").pack(anchor=tk.W)
        self.no_hardlinks_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.no_hardlinks_var, 
                 width=30).pack(anchor=tk.W, pady=(0, 10))
                 
    def create_paths_settings(self, parent):
        """Create download paths settings tab"""
        ttk.Label(parent, text="Download Paths:").pack(anchor=tk.W, pady=(0, 5))
        
        # Path list
        list_frame = ttk.Frame(parent)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.paths_listbox = tk.Listbox(list_frame)
        paths_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                   command=self.paths_listbox.yview)
        self.paths_listbox.configure(yscrollcommand=paths_scroll.set)
        
        self.paths_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        paths_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Path controls
        path_controls = ttk.Frame(parent)
        path_controls.pack(fill=tk.X, pady=5)
        
        self.path_var = tk.StringVar()
        ttk.Entry(path_controls, textvariable=self.path_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(path_controls, text="Add", 
                  command=self.add_path).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(path_controls, text="Remove", 
                  command=self.remove_path).pack(side=tk.LEFT)
                  
    def load_settings(self):
        """Load current settings"""
        self.dry_run_var.set(self.config_manager.get_setting("dry_run_default", True))
        self.confirm_var.set(self.config_manager.get_setting("confirmation_dialogs", True))
        self.auto_save_var.set(self.config_manager.get_setting("auto_save", True))
        self.log_level_var.set(self.config_manager.get_setting("log_level", "INFO"))
        
        tags = self.config_manager.get_tag_config()
        self.no_hardlinks_var.set(tags.get("no_hardlinks", "no-hardlinks"))
        
        # Load paths
        for path in self.config_manager.get_download_paths():
            self.paths_listbox.insert(tk.END, path)
            
    def save_settings(self):
        """Save settings"""
        self.config_manager.set_setting("dry_run_default", self.dry_run_var.get())
        self.config_manager.set_setting("confirmation_dialogs", self.confirm_var.get())
        self.config_manager.set_setting("auto_save", self.auto_save_var.get())
        self.config_manager.set_setting("log_level", self.log_level_var.get())
        
        # Save tags
        tags = {"no_hardlinks": self.no_hardlinks_var.get()}
        self.config_manager.set_setting("tags", tags)
        
        self.dialog.destroy()
        
    def add_path(self):
        """Add download path"""
        path = self.path_var.get().strip()
        if path:
            self.paths_listbox.insert(tk.END, path)
            self.config_manager.add_download_path(path)
            self.path_var.set("")
            
    def remove_path(self):
        """Remove selected download path"""
        selection = self.paths_listbox.curselection()
        if selection:
            path = self.paths_listbox.get(selection[0])
            self.paths_listbox.delete(selection[0])
            self.config_manager.remove_download_path(path)
            
    def reset_defaults(self):
        """Reset to default settings"""
        if messagebox.askyesno("Confirm", "Reset all settings to defaults?"):
            self.config_manager.reset_to_defaults()
            self.load_settings()
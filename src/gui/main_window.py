"""
TorrentManager Main Window
Primary GUI interface with tabbed feature layout
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import logging
from threading import Thread
import queue

from core.qbittorrent_manager import QBittorrentManager
from gui.dialogs import ConnectionDialog, ConfirmationDialog

class MainWindow:
    def __init__(self, root, config_manager):
        self.root = root
        self.config_manager = config_manager
        self.logger = logging.getLogger(__name__)
        self.qb_managers = {}  # Dictionary to store multiple QB instances
        self.log_queue = queue.Queue()
        
        self.setup_window()
        self.create_widgets()
        self.load_configuration()
        self.setup_logging_handler()
        
        # Start log processing
        self.process_logs()
        
    def setup_window(self):
        """Configure main window properties"""
        self.root.title("TorrentManager v1.0")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Configure grid weights for responsive design
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
    def create_widgets(self):
        """Create main UI components"""
        self.create_toolbar()
        self.create_main_content()
        self.create_status_bar()
        
    def create_toolbar(self):
        """Create top toolbar with connection management"""
        toolbar = ttk.Frame(self.root)
        toolbar.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Connection management
        ttk.Label(toolbar, text="Connections:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.connection_var = tk.StringVar()
        self.connection_combo = ttk.Combobox(toolbar, textvariable=self.connection_var, 
                                           state="readonly", width=20)
        self.connection_combo.pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(toolbar, text="Add Connection", 
                  command=self.add_connection).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Test Connection", 
                  command=self.test_connection).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Remove", 
                  command=self.remove_connection).pack(side=tk.LEFT, padx=5)
        
        # Settings
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        self.dry_run_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Dry Run Mode", 
                       variable=self.dry_run_var).pack(side=tk.LEFT, padx=5)
        
    def create_main_content(self):
        """Create main content area with tabs"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        
        # Create tabs for each feature
        self.create_unregistered_tab()
        self.create_recheck_tab()
        self.create_orphaned_tab()
        self.create_hardlink_tab()
        self.create_log_tab()
        
    def create_unregistered_tab(self):
        """Create tab for removing unregistered torrents"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Unregistered Torrents")
        
        # Description
        desc = ttk.Label(frame, text="Remove torrents that are no longer registered on their tracker")
        desc.pack(anchor=tk.W, padx=10, pady=5)
        
        # Controls
        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(controls, text="Scan for Unregistered", 
                  command=self.scan_unregistered).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls, text="Remove Selected", 
                  command=self.remove_unregistered).pack(side=tk.LEFT, padx=5)
        
        # Results tree
        self.unregistered_tree = self.create_results_tree(frame, 
            ["Name", "Size", "Tracker", "Status", "Cross-seeded"])
        
    def create_recheck_tab(self):
        """Create tab for rechecking paused torrents"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Recheck Paused")
        
        desc = ttk.Label(frame, text="Recheck paused torrents sorted by size and resume if completed")
        desc.pack(anchor=tk.W, padx=10, pady=5)
        
        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(controls, text="Find Paused Torrents", 
                  command=self.find_paused).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls, text="Recheck Selected", 
                  command=self.recheck_torrents).pack(side=tk.LEFT, padx=5)
        
        self.recheck_tree = self.create_results_tree(frame,
            ["Name", "Size", "Status", "Progress"])
        
    def create_orphaned_tab(self):
        """Create tab for removing orphaned files"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Orphaned Files")
        
        desc = ttk.Label(frame, text="Remove files in downloads directory not referenced by qBittorrent")
        desc.pack(anchor=tk.W, padx=10, pady=5)
        
        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(controls, text="Scan for Orphans", 
                  command=self.scan_orphans).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls, text="Remove Selected", 
                  command=self.remove_orphans).pack(side=tk.LEFT, padx=5)
        
        self.orphaned_tree = self.create_results_tree(frame,
            ["Path", "Size", "Modified"])
        
    def create_hardlink_tab(self):
        """Create tab for tagging non-hardlinked torrents"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Hardlink Tags")
        
        desc = ttk.Label(frame, text="Tag torrents that have no hardlinks outside the root folder")
        desc.pack(anchor=tk.W, padx=10, pady=5)
        
        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(controls, text="Analyze Hardlinks", 
                  command=self.analyze_hardlinks).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls, text="Apply Tags", 
                  command=self.apply_tags).pack(side=tk.LEFT, padx=5)
        
        self.hardlink_tree = self.create_results_tree(frame,
            ["Name", "Largest File", "External Links", "Action"])
        
    def create_log_tab(self):
        """Create tab for application logs"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Logs")
        
        # Log display
        self.log_display = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=20)
        self.log_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Log controls
        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(controls, text="Clear Logs", 
                  command=self.clear_logs).pack(side=tk.LEFT)
        ttk.Button(controls, text="Save Logs", 
                  command=self.save_logs).pack(side=tk.LEFT, padx=5)
        
    def create_results_tree(self, parent, columns):
        """Create a standardized treeview for results"""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        tree = ttk.Treeview(frame, columns=columns, show='tree headings')
        
        # Configure columns
        tree.column("#0", width=50, minwidth=30)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100, minwidth=50)
        
        # Scrollbars
        v_scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        h_scroll = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        # Grid layout
        tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")
        
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        
        return tree
        
    def create_status_bar(self):
        """Create bottom status bar"""
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, 
                             relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=2, column=0, sticky="ew", padx=2, pady=2)
        
    def load_configuration(self):
        """Load saved configuration and connections"""
        try:
            connections = self.config_manager.get_connections()
            self.connection_combo['values'] = list(connections.keys())
            if connections:
                self.connection_combo.current(0)
                
            # Initialize QB managers for each connection
            for name, config in connections.items():
                self.qb_managers[name] = QBittorrentManager(config)
                
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            
    def setup_logging_handler(self):
        """Setup logging handler to display logs in GUI"""
        class QueueHandler(logging.Handler):
            def __init__(self, log_queue):
                super().__init__()
                self.log_queue = log_queue
                
            def emit(self, record):
                self.log_queue.put(self.format(record))
                
        handler = QueueHandler(self.log_queue)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        logging.getLogger().addHandler(handler)
        
    def process_logs(self):
        """Process log messages from queue and display in GUI"""
        try:
            while not self.log_queue.empty():
                message = self.log_queue.get_nowait()
                self.log_display.insert(tk.END, message + "\n")
                self.log_display.see(tk.END)
        except queue.Empty:
            pass
        finally:
            # Schedule next check
            self.root.after(100, self.process_logs)
            
    # Connection Management
    def add_connection(self):
        """Add new qBittorrent connection"""
        dialog = ConnectionDialog(self.root)
        if dialog.result:
            name, config = dialog.result
            self.qb_managers[name] = QBittorrentManager(config)
            self.config_manager.add_connection(name, config)
            
            # Update combo box
            connections = list(self.qb_managers.keys())
            self.connection_combo['values'] = connections
            self.connection_combo.set(name)
            
            self.logger.info(f"Added connection: {name}")
            
    def test_connection(self):
        """Test selected connection"""
        selected = self.connection_var.get()
        if not selected or selected not in self.qb_managers:
            messagebox.showwarning("No Selection", "Please select a connection to test")
            return
            
        def test_thread():
            try:
                self.update_status(f"Testing connection to {selected}...")
                manager = self.qb_managers[selected]
                if manager.test_connection():
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Success", f"Connection to {selected} successful!"))
                    self.root.after(0, lambda: self.update_status(f"Connected to {selected}"))
                else:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Failed", f"Failed to connect to {selected}"))
                    self.root.after(0, lambda: self.update_status("Connection failed"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Error", f"Connection test failed: {str(e)}"))
                self.root.after(0, lambda: self.update_status("Ready"))
                
        Thread(target=test_thread, daemon=True).start()
        
    def remove_connection(self):
        """Remove selected connection"""
        selected = self.connection_var.get()
        if not selected:
            return
            
        if messagebox.askyesno("Confirm", f"Remove connection '{selected}'?"):
            if selected in self.qb_managers:
                del self.qb_managers[selected]
            self.config_manager.remove_connection(selected)
            
            # Update combo box
            connections = list(self.qb_managers.keys())
            self.connection_combo['values'] = connections
            if connections:
                self.connection_combo.current(0)
            else:
                self.connection_combo.set("")
                
            self.logger.info(f"Removed connection: {selected}")
            
    def update_status(self, message):
        """Update status bar"""
        self.status_var.set(message)
        
    # Feature placeholders - to be implemented
    def scan_unregistered(self):
        self.update_status("Scanning for unregistered torrents...")
        messagebox.showinfo("TODO", "Unregistered torrent scanning will be implemented next")
        
    def remove_unregistered(self):
        messagebox.showinfo("TODO", "Unregistered torrent removal will be implemented next")
        
    def find_paused(self):
        self.update_status("Finding paused torrents...")
        messagebox.showinfo("TODO", "Paused torrent finding will be implemented next")
        
    def recheck_torrents(self):
        messagebox.showinfo("TODO", "Torrent rechecking will be implemented next")
        
    def scan_orphans(self):
        self.update_status("Scanning for orphaned files...")
        messagebox.showinfo("TODO", "Orphaned file scanning will be implemented next")
        
    def remove_orphans(self):
        messagebox.showinfo("TODO", "Orphaned file removal will be implemented next")
        
    def analyze_hardlinks(self):
        self.update_status("Analyzing hardlinks...")
        messagebox.showinfo("TODO", "Hardlink analysis will be implemented next")
        
    def apply_tags(self):
        messagebox.showinfo("TODO", "Tag application will be implemented next")
        
    def clear_logs(self):
        """Clear log display"""
        self.log_display.delete(1.0, tk.END)
        
    def save_logs(self):
        """Save logs to file"""
        messagebox.showinfo("TODO", "Log saving will be implemented next")
        
    def cleanup(self):
        """Cleanup resources on application exit"""
        self.logger.info("Application shutting down")
        # Close any open connections
        for manager in self.qb_managers.values():
            if hasattr(manager, 'close'):
                manager.close()
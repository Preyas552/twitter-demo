# Publisher GUI Application for MQTT Twitter-like System

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from datetime import datetime
from mqtt_client import MQTTPublisher
from config_manager import *

class TwitterPublisherGUI:
    """GUI application for publishing tweets to MQTT topics."""
    
    def __init__(self):
        """Initialize the publisher GUI."""
        self.root = tk.Tk()
        self.mqtt_client = None
        self.setup_gui()
        self.setup_mqtt_client()
    
    def setup_gui(self):
        """Set up the GUI layout and widgets."""
        self.root.title("MQTT Twitter Publisher")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.resizable(True, True)
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights for responsive design
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="MQTT Twitter Publisher", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Connection status
        self.status_frame = ttk.Frame(main_frame)
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(self.status_frame, text="Status:").grid(row=0, column=0, sticky=tk.W)
        self.status_label = ttk.Label(self.status_frame, text="Disconnected", 
                                     foreground="red")
        self.status_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        # Username field
        ttk.Label(main_frame, text="Username:").grid(row=2, column=0, sticky=tk.W, pady=(0, 5))
        self.username_entry = ttk.Entry(main_frame, width=30)
        self.username_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Tweet message field
        ttk.Label(main_frame, text="Tweet Message:").grid(row=3, column=0, sticky=(tk.W, tk.N), pady=(0, 5))
        self.message_text = scrolledtext.ScrolledText(main_frame, width=40, height=6, wrap=tk.WORD)
        self.message_text.grid(row=3, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 5))
        
        # Character counter for message
        self.char_count_label = ttk.Label(main_frame, text=f"0/{MAX_MESSAGE_LENGTH}")
        self.char_count_label.grid(row=4, column=1, sticky=tk.E, pady=(0, 5))
        
        # Hashtag field
        ttk.Label(main_frame, text="Hashtag:").grid(row=5, column=0, sticky=tk.W, pady=(0, 5))
        hashtag_frame = ttk.Frame(main_frame)
        hashtag_frame.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        hashtag_frame.columnconfigure(1, weight=1)
        
        ttk.Label(hashtag_frame, text="#").grid(row=0, column=0)
        self.hashtag_entry = ttk.Entry(hashtag_frame, width=25)
        self.hashtag_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(2, 0))
        
        # Publish button
        self.publish_button = ttk.Button(main_frame, text="Publish Tweet", 
                                        command=self.handle_publish_click, state="disabled")
        self.publish_button.grid(row=6, column=0, columnspan=2, pady=20)
        
        # Status/feedback area
        status_frame = ttk.LabelFrame(main_frame, text="Activity Log", padding="5")
        status_frame.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        status_frame.columnconfigure(0, weight=1)
        status_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(status_frame, width=50, height=8, 
                                                 state=tk.DISABLED, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights for the main content area
        main_frame.rowconfigure(3, weight=1)  # Message text area
        main_frame.rowconfigure(7, weight=1)  # Log area
        
        # Bind events
        self.message_text.bind('<KeyRelease>', self.update_char_count)
        self.message_text.bind('<Button-1>', self.update_char_count)
        
        # Bind Enter key to publish (Ctrl+Enter)
        self.root.bind('<Control-Return>', lambda e: self.handle_publish_click())
        
        # Set focus to username field
        self.username_entry.focus()
    
    def update_char_count(self, event=None):
        """Update the character count for the message field."""
        content = self.message_text.get("1.0", tk.END).rstrip('\n')
        char_count = len(content)
        self.char_count_label.config(text=f"{char_count}/{MAX_MESSAGE_LENGTH}")
        
        # Change color if approaching limit
        if char_count > MAX_MESSAGE_LENGTH * 0.9:
            self.char_count_label.config(foreground="red")
        elif char_count > MAX_MESSAGE_LENGTH * 0.8:
            self.char_count_label.config(foreground="orange")
        else:
            self.char_count_label.config(foreground="black")
    
    def log_message(self, message: str, level: str = "INFO"):
        """Add a message to the activity log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def setup_mqtt_client(self):
        """Initialize and configure the MQTT client."""
        try:
            self.mqtt_client = MQTTPublisher("publisher_gui")
            
            # Add callbacks
            self.mqtt_client.add_connection_callback(self.on_mqtt_connected)
            self.mqtt_client.add_disconnection_callback(self.on_mqtt_disconnected)
            self.mqtt_client.add_publish_callback(self.on_message_published)
            
            # Connect in a separate thread to avoid blocking GUI
            threading.Thread(target=self.connect_to_broker, daemon=True).start()
            
        except Exception as e:
            self.log_message(f"Failed to initialize MQTT client: {e}", "ERROR")
            messagebox.showerror("Error", f"Failed to initialize MQTT client: {e}")
    
    def connect_to_broker(self):
        """Connect to MQTT broker in background thread."""
        self.log_message("Connecting to MQTT broker...")
        success = self.mqtt_client.connect_to_broker()
        
        if not success:
            self.root.after(0, lambda: self.log_message("Failed to connect to MQTT broker", "ERROR"))
    
    def on_mqtt_connected(self):
        """Handle MQTT connection success."""
        self.root.after(0, self._update_connection_status, True)
    
    def on_mqtt_disconnected(self):
        """Handle MQTT disconnection."""
        self.root.after(0, self._update_connection_status, False)
    
    def _update_connection_status(self, connected: bool):
        """Update GUI connection status (must be called from main thread)."""
        if connected:
            self.status_label.config(text="Connected", foreground="green")
            self.publish_button.config(state="normal")
            self.log_message("Connected to MQTT broker")
        else:
            self.status_label.config(text="Disconnected", foreground="red")
            self.publish_button.config(state="disabled")
            self.log_message("Disconnected from MQTT broker", "WARNING")
    
    def on_message_published(self, mid):
        """Handle successful message publication."""
        self.root.after(0, lambda: self.log_message(f"Tweet published successfully"))
    
    def handle_publish_click(self):
        """Handle publish button click."""
        if not self.mqtt_client or not self.mqtt_client.is_connected():
            messagebox.showerror("Error", "Not connected to MQTT broker")
            return
        
        # Get input values
        username = self.username_entry.get().strip()
        message = self.message_text.get("1.0", tk.END).strip()
        hashtag = self.hashtag_entry.get().strip()
        
        # Validate inputs
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            self.username_entry.focus()
            return
        
        if not message:
            messagebox.showerror("Error", "Please enter a tweet message")
            self.message_text.focus()
            return
        
        if not hashtag:
            messagebox.showerror("Error", "Please enter a hashtag")
            self.hashtag_entry.focus()
            return
        
        if len(message) > MAX_MESSAGE_LENGTH:
            messagebox.showerror("Error", f"Message too long (max {MAX_MESSAGE_LENGTH} characters)")
            self.message_text.focus()
            return
        
        # Publish tweet in background thread
        threading.Thread(target=self.publish_tweet, 
                        args=(username, message, hashtag), daemon=True).start()
    
    def publish_tweet(self, username: str, message: str, hashtag: str):
        """Publish tweet in background thread."""
        try:
            success = self.mqtt_client.publish_tweet(username, message, hashtag)
            
            if success:
                # Clear fields on successful publish
                self.root.after(0, self.clear_fields)
                self.root.after(0, lambda: self.log_message(f"Published to #{hashtag}: {username}: {message}"))
            else:
                self.root.after(0, lambda: self.log_message("Failed to publish tweet", "ERROR"))
                self.root.after(0, lambda: messagebox.showerror("Error", "Failed to publish tweet"))
                
        except Exception as e:
            self.root.after(0, lambda: self.log_message(f"Publish error: {e}", "ERROR"))
            self.root.after(0, lambda: messagebox.showerror("Error", f"Publish error: {e}"))
    
    def clear_fields(self):
        """Clear input fields after successful publish."""
        self.message_text.delete("1.0", tk.END)
        self.hashtag_entry.delete(0, tk.END)
        self.update_char_count()
        # Keep username for convenience
        self.message_text.focus()
    
    def run(self):
        """Start the GUI application."""
        try:
            self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
            self.root.mainloop()
        except KeyboardInterrupt:
            self.on_closing()
    
    def on_closing(self):
        """Handle application closing."""
        if self.mqtt_client:
            self.mqtt_client.disconnect()
        self.root.destroy()

if __name__ == "__main__":
    # Parse command line arguments
    config_manager.parse_command_line_args()
    
    # Test broker connection before starting GUI
    if not config_manager.test_broker_connection():
        print(f"Warning: Cannot connect to MQTT broker at {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT}")
        print("The application will start but may not function properly until broker is available.")
    
    try:
        app = TwitterPublisherGUI()
        app.run()
    except Exception as e:
        print(f"Application error: {e}")
        import traceback
        traceback.print_exc()
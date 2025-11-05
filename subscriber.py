# Subscriber GUI Application for MQTT Twitter-like System

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import queue
from datetime import datetime
from mqtt_client import MQTTSubscriber
from config_manager import *

class TwitterSubscriberGUI:
    """GUI application for subscribing to hashtags and receiving tweets."""
    
    def __init__(self):
        """Initialize the subscriber GUI."""
        self.root = tk.Tk()
        self.mqtt_client = None
        self.message_queue = queue.Queue()
        self.received_tweets = []
        self.setup_gui()
        self.setup_mqtt_client()
        self.start_message_processor()
    
    def setup_gui(self):
        """Set up the GUI layout and widgets."""
        self.root.title("MQTT Twitter Subscriber")
        self.root.geometry(f"{WINDOW_WIDTH + 100}x{WINDOW_HEIGHT + 100}")
        self.root.resizable(True, True)
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights for responsive design
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)  # Tweet display area
        
        # Title
        title_label = ttk.Label(main_frame, text="MQTT Twitter Subscriber", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, pady=(0, 20))
        
        # Connection and subscription controls frame
        controls_frame = ttk.LabelFrame(main_frame, text="Controls", padding="10")
        controls_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        controls_frame.columnconfigure(1, weight=1)
        
        # Connection status
        status_frame = ttk.Frame(controls_frame)
        status_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(status_frame, text="Status:").grid(row=0, column=0, sticky=tk.W)
        self.status_label = ttk.Label(status_frame, text="Disconnected", 
                                     foreground="red")
        self.status_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        # Hashtag subscription controls
        ttk.Label(controls_frame, text="Hashtag:").grid(row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        hashtag_frame = ttk.Frame(controls_frame)
        hashtag_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(0, 5), padx=(5, 0))
        hashtag_frame.columnconfigure(1, weight=1)
        
        ttk.Label(hashtag_frame, text="#").grid(row=0, column=0)
        self.hashtag_entry = ttk.Entry(hashtag_frame, width=20)
        self.hashtag_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(2, 5))
        
        # Subscribe/Unsubscribe buttons
        button_frame = ttk.Frame(controls_frame)
        button_frame.grid(row=1, column=2, sticky=tk.E, pady=(0, 5))
        
        self.subscribe_button = ttk.Button(button_frame, text="Subscribe", 
                                          command=self.handle_subscribe_click, state="disabled")
        self.subscribe_button.grid(row=0, column=0, padx=(0, 5))
        
        self.unsubscribe_button = ttk.Button(button_frame, text="Unsubscribe", 
                                            command=self.handle_unsubscribe_click, state="disabled")
        self.unsubscribe_button.grid(row=0, column=1)
        
        # Active subscriptions display
        subs_frame = ttk.Frame(controls_frame)
        subs_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        subs_frame.columnconfigure(1, weight=1)
        
        ttk.Label(subs_frame, text="Active Subscriptions:").grid(row=0, column=0, sticky=tk.W)
        self.subscriptions_label = ttk.Label(subs_frame, text="None", foreground="gray")
        self.subscriptions_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        # Tweet display area
        display_frame = ttk.LabelFrame(main_frame, text="Real-time Tweet Feed", padding="5")
        display_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        display_frame.columnconfigure(0, weight=1)
        display_frame.rowconfigure(0, weight=1)
        
        # Create tweet display with scrollbar
        self.tweet_listbox = tk.Listbox(display_frame, font=("Consolas", 10), 
                                       selectmode=tk.SINGLE, height=15)
        scrollbar = ttk.Scrollbar(display_frame, orient=tk.VERTICAL, command=self.tweet_listbox.yview)
        self.tweet_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.tweet_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Clear tweets button
        clear_frame = ttk.Frame(main_frame)
        clear_frame.grid(row=3, column=0, pady=(10, 0))
        
        self.clear_button = ttk.Button(clear_frame, text="Clear Tweets", 
                                      command=self.clear_tweets)
        self.clear_button.grid(row=0, column=0, padx=(0, 10))
        
        # Tweet counter
        self.tweet_count_label = ttk.Label(clear_frame, text="Tweets: 0")
        self.tweet_count_label.grid(row=0, column=1)
        
        # Bind events
        self.hashtag_entry.bind('<Return>', lambda e: self.handle_subscribe_click())
        self.tweet_listbox.bind('<Double-Button-1>', self.show_tweet_details)
        
        # Set focus to hashtag entry
        self.hashtag_entry.focus()
    
    def setup_mqtt_client(self):
        """Initialize and configure the MQTT client."""
        try:
            self.mqtt_client = MQTTSubscriber("subscriber_gui")
            
            # Add callbacks
            self.mqtt_client.add_connection_callback(self.on_mqtt_connected)
            self.mqtt_client.add_disconnection_callback(self.on_mqtt_disconnected)
            self.mqtt_client.add_message_callback(self.on_message_received)
            
            # Connect in a separate thread to avoid blocking GUI
            threading.Thread(target=self.connect_to_broker, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to initialize MQTT client: {e}")
    
    def connect_to_broker(self):
        """Connect to MQTT broker in background thread."""
        success = self.mqtt_client.connect_to_broker()
        
        if not success:
            self.message_queue.put(("error", "Failed to connect to MQTT broker"))
    
    def start_message_processor(self):
        """Start the message processor for thread-safe GUI updates."""
        self.process_message_queue()
    
    def process_message_queue(self):
        """Process messages from the queue for thread-safe GUI updates."""
        try:
            while True:
                message_type, data = self.message_queue.get_nowait()
                
                if message_type == "connection":
                    self._update_connection_status(data)
                elif message_type == "tweet":
                    self._add_tweet_to_display(data)
                elif message_type == "subscriptions":
                    self._update_subscriptions_display()
                elif message_type == "error":
                    messagebox.showerror("Error", data)
                    
        except queue.Empty:
            pass
        finally:
            # Schedule next check
            self.root.after(100, self.process_message_queue)
    
    def on_mqtt_connected(self):
        """Handle MQTT connection success."""
        self.message_queue.put(("connection", True))
    
    def on_mqtt_disconnected(self):
        """Handle MQTT disconnection."""
        self.message_queue.put(("connection", False))
    
    def on_message_received(self, topic: str, message: str):
        """Handle received MQTT messages."""
        tweet_data = {
            'topic': topic,
            'message': message,
            'timestamp': datetime.now()
        }
        self.message_queue.put(("tweet", tweet_data))
    
    def _update_connection_status(self, connected: bool):
        """Update GUI connection status (must be called from main thread)."""
        if connected:
            self.status_label.config(text="Connected", foreground="green")
            self.subscribe_button.config(state="normal")
            self.unsubscribe_button.config(state="normal")
        else:
            self.status_label.config(text="Disconnected", foreground="red")
            self.subscribe_button.config(state="disabled")
            self.unsubscribe_button.config(state="disabled")
    
    def _add_tweet_to_display(self, tweet_data):
        """Add a new tweet to the display (must be called from main thread)."""
        timestamp = tweet_data['timestamp'].strftime("%H:%M:%S")
        display_text = f"[{timestamp}] #{tweet_data['topic']}: {tweet_data['message']}"
        
        # Add to listbox
        self.tweet_listbox.insert(tk.END, display_text)
        
        # Auto-scroll to bottom
        self.tweet_listbox.see(tk.END)
        
        # Store tweet data
        self.received_tweets.append(tweet_data)
        
        # Limit stored tweets to prevent memory issues
        if len(self.received_tweets) > MESSAGE_HISTORY_LIMIT:
            self.received_tweets.pop(0)
            self.tweet_listbox.delete(0)
        
        # Update counter
        self.tweet_count_label.config(text=f"Tweets: {len(self.received_tweets)}")
    
    def _update_subscriptions_display(self):
        """Update the active subscriptions display."""
        if self.mqtt_client:
            subs = self.mqtt_client.get_active_subscriptions()
            if subs:
                subs_text = ", ".join(f"#{sub}" for sub in sorted(subs))
                self.subscriptions_label.config(text=subs_text, foreground="blue")
            else:
                self.subscriptions_label.config(text="None", foreground="gray")
    
    def handle_subscribe_click(self):
        """Handle subscribe button click."""
        if not self.mqtt_client or not self.mqtt_client.is_connected():
            messagebox.showerror("Error", "Not connected to MQTT broker")
            return
        
        hashtag = self.hashtag_entry.get().strip()
        
        if not hashtag:
            messagebox.showerror("Error", "Please enter a hashtag")
            self.hashtag_entry.focus()
            return
        
        # Subscribe in background thread
        threading.Thread(target=self.subscribe_to_hashtag, 
                        args=(hashtag,), daemon=True).start()
    
    def handle_unsubscribe_click(self):
        """Handle unsubscribe button click."""
        if not self.mqtt_client or not self.mqtt_client.is_connected():
            messagebox.showerror("Error", "Not connected to MQTT broker")
            return
        
        hashtag = self.hashtag_entry.get().strip()
        
        if not hashtag:
            messagebox.showerror("Error", "Please enter a hashtag")
            self.hashtag_entry.focus()
            return
        
        # Unsubscribe in background thread
        threading.Thread(target=self.unsubscribe_from_hashtag, 
                        args=(hashtag,), daemon=True).start()
    
    def subscribe_to_hashtag(self, hashtag: str):
        """Subscribe to hashtag in background thread."""
        try:
            success = self.mqtt_client.subscribe_to_hashtag(hashtag)
            
            if success:
                self.message_queue.put(("subscriptions", None))
                # Clear hashtag entry on successful subscription
                self.root.after(0, lambda: self.hashtag_entry.delete(0, tk.END))
            else:
                self.message_queue.put(("error", f"Failed to subscribe to #{hashtag}"))
                
        except Exception as e:
            self.message_queue.put(("error", f"Subscribe error: {e}"))
    
    def unsubscribe_from_hashtag(self, hashtag: str):
        """Unsubscribe from hashtag in background thread."""
        try:
            success = self.mqtt_client.unsubscribe_from_hashtag(hashtag)
            
            if success:
                self.message_queue.put(("subscriptions", None))
                # Clear hashtag entry on successful unsubscription
                self.root.after(0, lambda: self.hashtag_entry.delete(0, tk.END))
            else:
                self.message_queue.put(("error", f"Failed to unsubscribe from #{hashtag}"))
                
        except Exception as e:
            self.message_queue.put(("error", f"Unsubscribe error: {e}"))
    
    def clear_tweets(self):
        """Clear all tweets from the display."""
        self.tweet_listbox.delete(0, tk.END)
        self.received_tweets.clear()
        self.tweet_count_label.config(text="Tweets: 0")
    
    def show_tweet_details(self, event):
        """Show detailed tweet information on double-click."""
        selection = self.tweet_listbox.curselection()
        if selection and self.received_tweets:
            index = selection[0]
            if index < len(self.received_tweets):
                tweet = self.received_tweets[index]
                
                details = f"Topic: #{tweet['topic']}\n"
                details += f"Time: {tweet['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}\n"
                details += f"Message: {tweet['message']}"
                
                messagebox.showinfo("Tweet Details", details)
    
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
        app = TwitterSubscriberGUI()
        app.run()
    except Exception as e:
        print(f"Application error: {e}")
        import traceback
        traceback.print_exc()
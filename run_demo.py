#!/usr/bin/env python3
"""
Demo script for MQTT Twitter-like Pub-Sub System
Launches both publisher and subscriber applications for testing.
"""

import subprocess
import sys
import time
import threading
from config_manager import config_manager

def run_publisher():
    """Run the publisher application."""
    try:
        subprocess.run([sys.executable, "publisher.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Publisher exited with error: {e}")
    except KeyboardInterrupt:
        print("Publisher interrupted by user")

def run_subscriber():
    """Run the subscriber application."""
    try:
        subprocess.run([sys.executable, "subscriber.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Subscriber exited with error: {e}")
    except KeyboardInterrupt:
        print("Subscriber interrupted by user")

def main():
    """Main demo function."""
    print("MQTT Twitter-like Pub-Sub System Demo")
    print("=====================================")
    
    # Test broker connection
    print(f"Testing connection to MQTT broker at {config_manager.get('broker', 'host')}:{config_manager.get('broker', 'port')}...")
    
    if config_manager.test_broker_connection():
        print("✓ Broker connection successful")
    else:
        print("✗ Warning: Cannot connect to MQTT broker")
        print("  The applications will start but may not function properly.")
        print("  Please ensure the broker is running and accessible.")
    
    print("\nStarting applications...")
    print("- Publisher: GUI for posting tweets")
    print("- Subscriber: GUI for receiving tweets")
    print("\nPress Ctrl+C to stop both applications")
    
    # Start both applications in separate threads
    publisher_thread = threading.Thread(target=run_publisher, daemon=True)
    subscriber_thread = threading.Thread(target=run_subscriber, daemon=True)
    
    try:
        publisher_thread.start()
        time.sleep(1)  # Small delay to stagger startup
        subscriber_thread.start()
        
        # Wait for threads to complete
        publisher_thread.join()
        subscriber_thread.join()
        
    except KeyboardInterrupt:
        print("\nDemo interrupted by user. Shutting down...")
        sys.exit(0)

if __name__ == "__main__":
    main()
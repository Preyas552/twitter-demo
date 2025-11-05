# Base MQTT Client Module for Twitter-like Pub-Sub System

import paho.mqtt.client as mqtt
import time
import threading
import logging
from typing import Callable, Optional
from config_manager import *

class BaseMQTTClient:
    """Base MQTT client class with connection management and error handling."""
    
    def __init__(self, client_id: str):
        """Initialize MQTT client with connection management."""
        self.client_id = client_id
        self.client = mqtt.Client(client_id)
        self.connected = False
        self.reconnect_delay = RECONNECT_DELAY_MIN
        self.connection_callbacks = []
        self.disconnection_callbacks = []
        
        # Set up MQTT client callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_log = self._on_log
        
        # Configure logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(f"MQTT-{client_id}")
    
    def connect_to_broker(self, host: str = MQTT_BROKER_HOST, port: int = MQTT_BROKER_PORT) -> bool:
        """Connect to MQTT broker with error handling."""
        try:
            self.logger.info(f"Connecting to MQTT broker at {host}:{port}")
            self.client.connect(host, port, MQTT_KEEPALIVE)
            self.client.loop_start()
            
            # Wait for connection with timeout
            timeout = CONNECTION_TIMEOUT
            while not self.connected and timeout > 0:
                time.sleep(0.1)
                timeout -= 0.1
            
            if self.connected:
                self.logger.info("Successfully connected to MQTT broker")
                self.reconnect_delay = RECONNECT_DELAY_MIN
                return True
            else:
                self.logger.error("Connection timeout")
                return False
                
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MQTT broker."""
        if self.connected:
            self.client.loop_stop()
            self.client.disconnect()
            self.connected = False
            self.logger.info("Disconnected from MQTT broker")
    
    def add_connection_callback(self, callback: Callable):
        """Add callback for connection events."""
        self.connection_callbacks.append(callback)
    
    def add_disconnection_callback(self, callback: Callable):
        """Add callback for disconnection events."""
        self.disconnection_callbacks.append(callback)
    
    def _on_connect(self, client, userdata, flags, rc):
        """Handle MQTT connection callback."""
        if rc == 0:
            self.connected = True
            self.logger.info("MQTT connection successful")
            for callback in self.connection_callbacks:
                try:
                    callback()
                except Exception as e:
                    self.logger.error(f"Connection callback error: {e}")
        else:
            self.connected = False
            error_messages = {
                1: "Connection refused - incorrect protocol version",
                2: "Connection refused - invalid client identifier",
                3: "Connection refused - server unavailable",
                4: "Connection refused - bad username or password",
                5: "Connection refused - not authorised"
            }
            error_msg = error_messages.get(rc, f"Connection refused - unknown error ({rc})")
            self.logger.error(error_msg)
            self._schedule_reconnect()
    
    def _on_disconnect(self, client, userdata, rc):
        """Handle MQTT disconnection callback."""
        self.connected = False
        self.logger.warning(f"Disconnected from MQTT broker (code: {rc})")
        
        for callback in self.disconnection_callbacks:
            try:
                callback()
            except Exception as e:
                self.logger.error(f"Disconnection callback error: {e}")
        
        if rc != 0:  # Unexpected disconnection
            self._schedule_reconnect()
    
    def _on_log(self, client, userdata, level, buf):
        """Handle MQTT logging."""
        self.logger.debug(f"MQTT Log: {buf}")
    
    def _schedule_reconnect(self):
        """Schedule automatic reconnection with exponential backoff."""
        def reconnect():
            time.sleep(self.reconnect_delay)
            if not self.connected:
                self.logger.info(f"Attempting reconnection (delay: {self.reconnect_delay}s)")
                success = self.connect_to_broker()
                if not success:
                    self.reconnect_delay = min(self.reconnect_delay * 2, RECONNECT_DELAY_MAX)
                    self._schedule_reconnect()
        
        threading.Thread(target=reconnect, daemon=True).start()
    
    def is_connected(self) -> bool:
        """Check if client is connected to broker."""
        return self.connected


class MQTTPublisher(BaseMQTTClient):
    """MQTT Publisher client for posting tweets."""
    
    def __init__(self, client_id: str = "twitter_publisher"):
        """Initialize MQTT publisher."""
        super().__init__(client_id)
        self.publish_callbacks = []
        self.client.on_publish = self._on_publish
    
    def publish_tweet(self, username: str, message: str, hashtag: str) -> bool:
        """
        Publish a tweet message to the specified hashtag topic.
        
        Args:
            username: The username of the tweet author
            message: The tweet message content
            hashtag: The hashtag topic (without #)
        
        Returns:
            bool: True if publish was successful, False otherwise
        """
        if not self.connected:
            self.logger.error("Cannot publish: Not connected to broker")
            return False
        
        # Validate inputs
        if not self._validate_tweet_data(username, message, hashtag):
            return False
        
        # Format message according to specification: "<username>: <tweet_message>"
        formatted_message = f"{username}: {message}"
        
        # Clean hashtag (remove # if present)
        topic = hashtag.lstrip('#').strip()
        
        try:
            # Publish with QoS 0 for real-time delivery
            result = self.client.publish(topic, formatted_message, qos=MQTT_QOS)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                self.logger.info(f"Published tweet to #{topic}: {formatted_message}")
                return True
            else:
                self.logger.error(f"Publish failed with code: {result.rc}")
                return False
                
        except Exception as e:
            self.logger.error(f"Publish error: {e}")
            return False
    
    def add_publish_callback(self, callback: Callable):
        """Add callback for publish events."""
        self.publish_callbacks.append(callback)
    
    def _validate_tweet_data(self, username: str, message: str, hashtag: str) -> bool:
        """Validate tweet data before publishing."""
        if not username or not username.strip():
            self.logger.error("Username cannot be empty")
            return False
        
        if not message or not message.strip():
            self.logger.error("Message cannot be empty")
            return False
        
        if not hashtag or not hashtag.strip():
            self.logger.error("Hashtag cannot be empty")
            return False
        
        if len(username) > MAX_USERNAME_LENGTH:
            self.logger.error(f"Username too long (max {MAX_USERNAME_LENGTH} characters)")
            return False
        
        if len(message) > MAX_MESSAGE_LENGTH:
            self.logger.error(f"Message too long (max {MAX_MESSAGE_LENGTH} characters)")
            return False
        
        if len(hashtag) > MAX_HASHTAG_LENGTH:
            self.logger.error(f"Hashtag too long (max {MAX_HASHTAG_LENGTH} characters)")
            return False
        
        # Check for invalid characters in hashtag
        invalid_chars = [' ', '\t', '\n', '+', '#', '/', '\\']
        for char in invalid_chars:
            if char in hashtag:
                self.logger.error(f"Invalid character '{char}' in hashtag")
                return False
        
        return True
    
    def _on_publish(self, client, userdata, mid):
        """Handle MQTT publish callback."""
        self.logger.debug(f"Message published successfully (mid: {mid})")
        for callback in self.publish_callbacks:
            try:
                callback(mid)
            except Exception as e:
                self.logger.error(f"Publish callback error: {e}")


class MQTTSubscriber(BaseMQTTClient):
    """MQTT Subscriber client for receiving tweets."""
    
    def __init__(self, client_id: str = "twitter_subscriber"):
        """Initialize MQTT subscriber."""
        super().__init__(client_id)
        self.active_subscriptions = set()
        self.message_callbacks = []
        self.subscribe_callbacks = []
        self.unsubscribe_callbacks = []
        
        # Set up MQTT client callbacks
        self.client.on_message = self._on_message
        self.client.on_subscribe = self._on_subscribe
        self.client.on_unsubscribe = self._on_unsubscribe
    
    def subscribe_to_hashtag(self, hashtag: str) -> bool:
        """
        Subscribe to a hashtag topic with proper tracking.
        
        Args:
            hashtag: The hashtag to subscribe to (without #)
        
        Returns:
            bool: True if subscription was successful, False otherwise
        """
        if not self.connected:
            self.logger.error("Cannot subscribe: Not connected to broker")
            return False
        
        # Validate hashtag
        if not self._validate_hashtag(hashtag):
            return False
        
        # Clean hashtag (remove # if present)
        topic = hashtag.lstrip('#').strip()
        
        if topic in self.active_subscriptions:
            self.logger.warning(f"Already subscribed to #{topic}")
            return True
        
        try:
            result, mid = self.client.subscribe(topic, qos=MQTT_QOS)
            
            if result == mqtt.MQTT_ERR_SUCCESS:
                self.active_subscriptions.add(topic)
                self.logger.info(f"Successfully subscribed to #{topic}")
                return True
            else:
                self.logger.error(f"Subscribe failed with code: {result}")
                return False
                
        except Exception as e:
            self.logger.error(f"Subscribe error: {e}")
            return False
    
    def unsubscribe_from_hashtag(self, hashtag: str) -> bool:
        """
        Unsubscribe from a hashtag topic with proper tracking.
        
        Args:
            hashtag: The hashtag to unsubscribe from (without #)
        
        Returns:
            bool: True if unsubscription was successful, False otherwise
        """
        if not self.connected:
            self.logger.error("Cannot unsubscribe: Not connected to broker")
            return False
        
        # Clean hashtag (remove # if present)
        topic = hashtag.lstrip('#').strip()
        
        if topic not in self.active_subscriptions:
            self.logger.warning(f"Not subscribed to #{topic}")
            return True
        
        try:
            result, mid = self.client.unsubscribe(topic)
            
            if result == mqtt.MQTT_ERR_SUCCESS:
                self.active_subscriptions.discard(topic)
                self.logger.info(f"Successfully unsubscribed from #{topic}")
                return True
            else:
                self.logger.error(f"Unsubscribe failed with code: {result}")
                return False
                
        except Exception as e:
            self.logger.error(f"Unsubscribe error: {e}")
            return False
    
    def get_active_subscriptions(self) -> set:
        """Get set of currently active subscriptions."""
        return self.active_subscriptions.copy()
    
    def add_message_callback(self, callback: Callable):
        """Add callback for received messages."""
        self.message_callbacks.append(callback)
    
    def add_subscribe_callback(self, callback: Callable):
        """Add callback for subscription events."""
        self.subscribe_callbacks.append(callback)
    
    def add_unsubscribe_callback(self, callback: Callable):
        """Add callback for unsubscription events."""
        self.unsubscribe_callbacks.append(callback)
    
    def _validate_hashtag(self, hashtag: str) -> bool:
        """Validate hashtag format."""
        if not hashtag or not hashtag.strip():
            self.logger.error("Hashtag cannot be empty")
            return False
        
        clean_hashtag = hashtag.lstrip('#').strip()
        
        if len(clean_hashtag) > MAX_HASHTAG_LENGTH:
            self.logger.error(f"Hashtag too long (max {MAX_HASHTAG_LENGTH} characters)")
            return False
        
        # Check for invalid characters in hashtag
        invalid_chars = [' ', '\t', '\n', '+', '#', '/', '\\']
        for char in invalid_chars:
            if char in clean_hashtag:
                self.logger.error(f"Invalid character '{char}' in hashtag")
                return False
        
        return True
    
    def _on_message(self, client, userdata, msg):
        """Handle received MQTT messages."""
        try:
            topic = msg.topic
            message = msg.payload.decode('utf-8')
            
            self.logger.info(f"Received message from #{topic}: {message}")
            
            # Call message callbacks
            for callback in self.message_callbacks:
                try:
                    callback(topic, message)
                except Exception as e:
                    self.logger.error(f"Message callback error: {e}")
                    
        except Exception as e:
            self.logger.error(f"Message processing error: {e}")
    
    def _on_subscribe(self, client, userdata, mid, granted_qos):
        """Handle MQTT subscription callback."""
        self.logger.debug(f"Subscription confirmed (mid: {mid}, qos: {granted_qos})")
        
        for callback in self.subscribe_callbacks:
            try:
                callback(mid, granted_qos)
            except Exception as e:
                self.logger.error(f"Subscribe callback error: {e}")
    
    def _on_unsubscribe(self, client, userdata, mid):
        """Handle MQTT unsubscription callback."""
        self.logger.debug(f"Unsubscription confirmed (mid: {mid})")
        
        for callback in self.unsubscribe_callbacks:
            try:
                callback(mid)
            except Exception as e:
                self.logger.error(f"Unsubscribe callback error: {e}")
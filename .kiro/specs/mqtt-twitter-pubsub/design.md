# Design Document

## Overview

The MQTT Twitter-like Pub-Sub system consists of two main GUI applications that communicate through an MQTT broker. The Publisher GUI allows users to post tweets to specific hashtag topics, while the Subscriber GUI enables users to subscribe to hashtags and receive real-time tweet updates. The system leverages the MQTT protocol's publish-subscribe pattern to enable scalable, real-time messaging between multiple clients.

## Architecture

```mermaid
graph TB
    subgraph "Client Applications"
        PUB[Publisher GUI<br/>publisher.py]
        SUB1[Subscriber GUI<br/>subscriber.py]
        SUB2[Subscriber GUI<br/>subscriber.py]
        SUB3[Subscriber GUI<br/>subscriber.py]
    end
    
    subgraph "MQTT Infrastructure"
        BROKER[MQTT Broker<br/>test.mosquitto.org:1883]
    end
    
    PUB -->|Publish to hashtag topics| BROKER
    BROKER -->|Deliver messages| SUB1
    BROKER -->|Deliver messages| SUB2
    BROKER -->|Deliver messages| SUB3
    
    subgraph "Message Flow"
        MSG[Message Format:<br/>"username: tweet_message"]
        TOPIC[Topic Format:<br/>"hashtag"]
    end
```

The architecture follows a decentralized pattern where:
- Multiple publishers can post to the same hashtag topics
- Multiple subscribers can receive messages from the same topics
- The MQTT broker handles message routing and delivery
- No direct communication occurs between clients

## Components and Interfaces

### Publisher Component (publisher.py)

**GUI Elements:**
- Username input field (Entry widget)
- Tweet message input field (Text widget or large Entry)
- Hashtag input field (Entry widget)
- Publish Tweet button (Button widget)
- Status display area (Label widget)

**MQTT Interface:**
- MQTT client connection to broker
- Message publishing functionality
- Connection status monitoring
- Error handling for network issues

**Core Methods:**
```python
class TwitterPublisher:
    def __init__(self)
    def connect_to_broker(self)
    def publish_tweet(self, username, message, hashtag)
    def on_connect(self, client, userdata, flags, rc)
    def on_publish(self, client, userdata, mid)
    def create_gui(self)
    def handle_publish_click(self)
```

### Subscriber Component (subscriber.py)

**GUI Elements:**
- Hashtag input field (Entry widget)
- Subscribe button (Button widget)
- Unsubscribe button (Button widget)
- Tweet display area (Listbox or Text widget with scrollbar)
- Connection status indicator (Label widget)
- Currently subscribed hashtags display (Label or Listbox)

**MQTT Interface:**
- MQTT client connection to broker
- Topic subscription/unsubscription functionality
- Message reception and processing
- Multiple topic management

**Core Methods:**
```python
class TwitterSubscriber:
    def __init__(self)
    def connect_to_broker(self)
    def subscribe_to_hashtag(self, hashtag)
    def unsubscribe_from_hashtag(self, hashtag)
    def on_connect(self, client, userdata, flags, rc)
    def on_message(self, client, userdata, msg)
    def on_subscribe(self, client, userdata, mid, granted_qos)
    def on_unsubscribe(self, client, userdata, mid)
    def create_gui(self)
    def update_tweet_display(self, tweet)
    def handle_subscribe_click(self)
    def handle_unsubscribe_click(self)
```

### MQTT Configuration

**Broker Settings:**
- Host: test.mosquitto.org (or configurable)
- Port: 1883 (standard MQTT port)
- Keep-alive: 60 seconds
- Clean session: True

**Topic Structure:**
- Topics are hashtags without the '#' symbol
- Example: "python", "coding", "tech"
- Case-sensitive topic matching

**Quality of Service (QoS):**
- QoS 0 (At most once delivery) for real-time messaging
- Suitable for social media where occasional message loss is acceptable

## Data Models

### Message Format

**Published Message Structure:**
```
Format: "<username>: <tweet_message>"
Example: "john_doe: Just learned about MQTT protocol! #coding"
Topic: "coding"
```

**Internal Data Structures:**

```python
# Publisher data
class TweetData:
    username: str
    message: str
    hashtag: str
    timestamp: datetime

# Subscriber data
class ReceivedTweet:
    content: str  # Full formatted message
    topic: str    # Hashtag topic
    timestamp: datetime
    
class SubscriptionManager:
    active_subscriptions: Set[str]  # Set of subscribed hashtags
    received_tweets: List[ReceivedTweet]
```

### GUI State Management

**Publisher State:**
- Connection status (Connected/Disconnected/Connecting)
- Last published message info
- Input field validation states

**Subscriber State:**
- Connection status
- Active subscriptions list
- Tweet history buffer (limited size for performance)
- GUI update queue for thread safety

## Error Handling

### Connection Errors

**Network Connectivity Issues:**
- Implement automatic reconnection with exponential backoff
- Display connection status in GUI
- Queue messages during disconnection (publisher only)
- Graceful degradation when broker is unavailable

**Error Recovery Strategies:**
```python
def handle_connection_error(self, error_code):
    if error_code == CONNACK_REFUSED_PROTOCOL_VERSION:
        # Try different MQTT version
    elif error_code == CONNACK_REFUSED_SERVER_UNAVAILABLE:
        # Implement retry with backoff
    else:
        # Display user-friendly error message
```

### Message Handling Errors

**Invalid Input Validation:**
- Empty username/message/hashtag fields
- Special characters in hashtags
- Message length limits
- Input sanitization

**MQTT Protocol Errors:**
- Failed message publishing
- Subscription failures
- Topic name validation
- QoS negotiation failures

### GUI Thread Safety

**Tkinter Thread Safety:**
- Use queue.Queue for cross-thread communication
- Update GUI only from main thread
- Implement periodic GUI updates using after() method

```python
import queue
import threading

class ThreadSafeGUI:
    def __init__(self):
        self.message_queue = queue.Queue()
        self.root.after(100, self.process_queue)
    
    def process_queue(self):
        try:
            while True:
                message = self.message_queue.get_nowait()
                self.update_display(message)
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.process_queue)
```

## Testing Strategy

### Unit Testing

**Publisher Testing:**
- MQTT client connection testing
- Message formatting validation
- GUI input validation
- Error handling verification

**Subscriber Testing:**
- Subscription management testing
- Message reception and display
- Multi-topic subscription handling
- GUI update mechanisms

### Integration Testing

**End-to-End Message Flow:**
- Publisher → Broker → Subscriber message delivery
- Multiple subscriber message broadcasting
- Subscription/unsubscription functionality
- Connection recovery testing

**GUI Integration Testing:**
- User interaction workflows
- Real-time display updates
- Error message presentation
- Thread safety validation

### Manual Testing Scenarios

**Multi-User Testing:**
1. Start multiple publisher instances
2. Start multiple subscriber instances
3. Verify message delivery to all subscribers
4. Test concurrent publishing and subscribing
5. Validate hashtag topic consistency

**Network Resilience Testing:**
1. Disconnect/reconnect network during operation
2. Test broker unavailability scenarios
3. Verify message queuing and delivery
4. Test graceful error handling

### Performance Considerations

**Message Throughput:**
- Handle high-frequency message publishing
- Efficient GUI updates for rapid message streams
- Memory management for tweet history

**Scalability:**
- Support for multiple simultaneous subscriptions
- Efficient topic management
- Resource cleanup on application exit

**GUI Responsiveness:**
- Non-blocking MQTT operations
- Smooth real-time updates
- Responsive user interactions during network operations
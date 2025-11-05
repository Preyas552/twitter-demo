# MQTT Twitter-like Pub-Sub System

A distributed Publish-Subscribe application using MQTT protocol that simulates a Twitter-like platform where users can post tweets and subscribe to hashtags for real-time updates.

## 🚀 Features

- **Real-time messaging**: Instant tweet delivery using MQTT protocol
- **Publisher GUI**: Easy-to-use interface for posting tweets with hashtags
- **Subscriber GUI**: Real-time feed of tweets from subscribed hashtags
- **Multi-user support**: Multiple publishers and subscribers can operate simultaneously
- **Configurable broker**: Support for both public and local MQTT brokers
- **Robust error handling**: Automatic reconnection and graceful error recovery
- **Comprehensive testing**: Unit, integration, and performance tests included

## 📋 Requirements

- Python 3.7 or higher
- MQTT broker (default: test.mosquitto.org, or local Mosquitto installation)

## 🛠️ Installation

1. **Clone or download the project files**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify MQTT broker connectivity:**
   ```bash
   python -c "from config_manager import config_manager; print('Broker available:', config_manager.test_broker_connection())"
   ```

## 🎯 Quick Start

### Option 1: Run Demo (Recommended)
Launch both applications simultaneously:
```bash
python run_demo.py
```

### Option 2: Run Applications Separately

**Start the Publisher:**
```bash
python publisher.py
```

**Start the Subscriber:**
```bash
python subscriber.py
```

## 📖 Usage Guide

### Publisher Application

1. **Launch the publisher** using one of the methods above
2. **Fill in the fields:**
   - **Username**: Your display name (e.g., "alice")
   - **Tweet Message**: Your message content (max 280 characters)
   - **Hashtag**: Topic without # symbol (e.g., "python", "coding")
3. **Click "Publish Tweet"** to send your message
4. **View activity log** to confirm successful publishing

**Publisher Features:**
- Character counter for tweet messages
- Input validation and error messages
- Connection status indicator
- Activity log for published tweets
- Keyboard shortcut: Ctrl+Enter to publish

### Subscriber Application

1. **Launch the subscriber** using one of the methods above
2. **Subscribe to hashtags:**
   - Enter hashtag in the input field (without #)
   - Click "Subscribe" button
3. **View real-time tweets** in the feed area
4. **Manage subscriptions:**
   - See active subscriptions in the status area
   - Unsubscribe by entering hashtag and clicking "Unsubscribe"
5. **Interact with tweets:**
   - Double-click any tweet for detailed information
   - Use "Clear Tweets" to empty the feed

**Subscriber Features:**
- Real-time tweet feed with timestamps
- Multiple simultaneous hashtag subscriptions
- Tweet counter and history management
- Connection status monitoring
- Chronological message ordering

## ⚙️ Configuration

### Using Configuration File

Create or modify `mqtt_config.json`:
```json
{
    "broker": {
        "host": "test.mosquitto.org",
        "port": 1883,
        "keepalive": 60,
        "qos": 0
    },
    "limits": {
        "max_message_length": 280,
        "max_username_length": 50,
        "max_hashtag_length": 50
    }
}
```

### Using Command Line Arguments

**Custom broker:**
```bash
python publisher.py --broker-host localhost --broker-port 1883
python subscriber.py --broker-host localhost --broker-port 1883
```

**Custom config file:**
```bash
python publisher.py --config my_config.json
```

### Local MQTT Broker Setup

**Install Mosquitto (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
```

**Install Mosquitto (macOS with Homebrew):**
```bash
brew install mosquitto
brew services start mosquitto
```

**Test local broker:**
```bash
mosquitto_pub -h localhost -t test -m "Hello World"
mosquitto_sub -h localhost -t test
```

## 🧪 Testing

### Run All Tests
```bash
python tests/run_all_tests.py
```

### Run Specific Test Suites

**Core functionality tests:**
```bash
python tests/test_mqtt_client.py
```

**Integration tests:**
```bash
python tests/test_integration.py
```

**Multi-client tests:**
```bash
python tests/test_multi_client.py
```

**Performance tests:**
```bash
python tests/test_performance.py
```

## 📁 Project Structure

```
mqtt-twitter-pubsub/
├── publisher.py              # Publisher GUI application
├── subscriber.py             # Subscriber GUI application
├── mqtt_client.py            # Core MQTT client classes
├── config_manager.py         # Configuration management
├── mqtt_config.json          # Configuration file
├── run_demo.py              # Demo launcher script
├── requirements.txt          # Python dependencies
├── README.md                # This documentation
└── tests/                   # Test suite
    ├── __init__.py
    ├── run_all_tests.py     # Test runner
    ├── test_mqtt_client.py  # Core functionality tests
    ├── test_integration.py  # Integration tests
    ├── test_multi_client.py # Multi-client tests
    └── test_performance.py  # Performance tests
```

## 🔧 Troubleshooting

### Connection Issues

**Problem**: "Cannot connect to MQTT broker"
- **Solution**: Verify broker is running and accessible
- **Check**: `telnet test.mosquitto.org 1883` or `telnet localhost 1883`
- **Alternative**: Try different public broker in config

**Problem**: "Connection timeout"
- **Solution**: Check firewall settings and network connectivity
- **Check**: Internet connection and broker port accessibility

### Message Issues

**Problem**: "Messages not being received"
- **Solution**: Verify both apps use same broker and hashtag format
- **Check**: Hashtag spelling and case sensitivity
- **Debug**: Check activity logs in both applications

**Problem**: "Invalid hashtag format"
- **Solution**: Use alphanumeric characters only, no spaces or special chars
- **Valid**: "python", "coding123", "tech"
- **Invalid**: "python code", "tech!", "my#tag"

### Performance Issues

**Problem**: "Slow message delivery"
- **Solution**: Use local broker for better performance
- **Check**: Network latency to broker
- **Optimize**: Reduce message frequency if needed

**Problem**: "High memory usage"
- **Solution**: Clear tweet history regularly
- **Check**: Close unused applications
- **Limit**: Reduce MESSAGE_HISTORY_LIMIT in config

## 🤝 Multi-User Testing

### Testing Scenario 1: Multiple Publishers
1. Start multiple publisher instances
2. Use different usernames
3. Publish to same hashtag
4. Verify all messages appear in subscriber

### Testing Scenario 2: Multiple Subscribers
1. Start multiple subscriber instances
2. Subscribe to same hashtag
3. Publish from one publisher
4. Verify all subscribers receive message

### Testing Scenario 3: Different Hashtags
1. Start publisher and subscriber
2. Subscribe to hashtag "test1"
3. Publish to hashtag "test2"
4. Verify no message received (correct behavior)
5. Publish to hashtag "test1"
6. Verify message received

## 📊 Performance Characteristics

- **Message throughput**: 10+ messages/second per publisher
- **Latency**: < 1 second average delivery time
- **Scalability**: Supports 10+ concurrent clients
- **Memory usage**: < 50MB per application instance
- **Reliability**: Automatic reconnection on network issues

## 🔒 Security Notes

- Uses unencrypted MQTT (port 1883) by default
- For production use, consider MQTT over TLS (port 8883)
- No authentication implemented - suitable for testing/demo only
- Messages are not encrypted in transit

## 📄 License

This project is for educational and demonstration purposes.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section above
2. Run the test suite to verify system functionality
3. Check MQTT broker connectivity and configuration
4. Review application logs for error messages
# Troubleshooting Guide

This guide helps resolve common issues with the MQTT Twitter-like Pub-Sub System.

## 🔍 Diagnostic Steps

### 1. Test Broker Connection
```bash
python -c "from config_manager import config_manager; print('Broker available:', config_manager.test_broker_connection())"
```

### 2. Check Configuration
```bash
python -c "from config_manager import config_manager; print('Broker:', config_manager.get('broker', 'host'), ':', config_manager.get('broker', 'port'))"
```

### 3. Run System Tests
```bash
python tests/run_all_tests.py
```

## 🚨 Common Issues

### Connection Problems

#### Issue: "Cannot connect to MQTT broker"
**Symptoms:**
- Red "Disconnected" status in GUI
- "Failed to connect to MQTT broker" in logs
- Publish/Subscribe buttons disabled

**Causes & Solutions:**

1. **Broker not running**
   ```bash
   # Test connection manually
   telnet test.mosquitto.org 1883
   # or for local broker
   telnet localhost 1883
   ```
   - **Solution**: Start local broker or use different public broker

2. **Network/Firewall issues**
   ```bash
   # Check if port is blocked
   nmap -p 1883 test.mosquitto.org
   ```
   - **Solution**: Configure firewall to allow port 1883

3. **Wrong broker configuration**
   - **Solution**: Check `mqtt_config.json` or use command line args:
   ```bash
   python publisher.py --broker-host your-broker.com --broker-port 1883
   ```

#### Issue: "Connection timeout"
**Symptoms:**
- Long delay before connection failure
- "Connection timeout" in logs

**Solutions:**
1. **Reduce connection timeout**:
   ```json
   {
     "broker": {
       "connection_timeout": 5
     }
   }
   ```

2. **Try different broker**:
   ```bash
   python publisher.py --broker-host broker.hivemq.com
   ```

3. **Check DNS resolution**:
   ```bash
   nslookup test.mosquitto.org
   ```

### Message Delivery Issues

#### Issue: "Messages not being received"
**Symptoms:**
- Publisher shows successful publish
- Subscriber doesn't receive messages
- No error messages

**Debugging Steps:**

1. **Verify same broker**:
   - Both apps must connect to same broker
   - Check connection status in both GUIs

2. **Check hashtag consistency**:
   ```python
   # Test hashtag format
   publisher_hashtag = "python"    # What you typed in publisher
   subscriber_hashtag = "python"   # What you typed in subscriber
   # Must be exactly the same (case-sensitive)
   ```

3. **Verify subscription**:
   - Check "Active Subscriptions" in subscriber GUI
   - Should show the hashtag you subscribed to

4. **Test with simple case**:
   - Use simple hashtag like "test"
   - Use short message like "hello"
   - Verify both apps show "Connected" status

#### Issue: "Duplicate messages received"
**Symptoms:**
- Same message appears multiple times
- Message counter increases rapidly

**Causes & Solutions:**

1. **Multiple subscriptions to same hashtag**:
   - **Solution**: Unsubscribe and re-subscribe once

2. **Multiple subscriber instances**:
   - **Solution**: This is normal behavior - each instance receives the message

3. **Network issues causing retransmission**:
   - **Solution**: Check network stability

### GUI Issues

#### Issue: "Application won't start"
**Symptoms:**
- Error on startup
- GUI doesn't appear

**Solutions:**

1. **Missing dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Python version issues**:
   ```bash
   python --version  # Should be 3.7+
   ```

3. **Tkinter not available**:
   ```bash
   # Ubuntu/Debian
   sudo apt install python3-tk
   
   # CentOS/RHEL
   sudo yum install tkinter
   ```

#### Issue: "GUI freezes or becomes unresponsive"
**Symptoms:**
- Interface stops responding
- Cannot click buttons

**Solutions:**

1. **Force close and restart**:
   ```bash
   # Kill all Python processes
   pkill -f python
   ```

2. **Check system resources**:
   ```bash
   # Monitor memory and CPU usage
   top -p $(pgrep -f python)
   ```

3. **Reduce message frequency**:
   - Avoid rapid publishing (< 100ms between messages)
   - Clear tweet history regularly

### Performance Issues

#### Issue: "Slow message delivery"
**Symptoms:**
- Long delay between publish and receive
- Messages arrive out of order

**Solutions:**

1. **Use local broker**:
   ```bash
   # Install and start Mosquitto locally
   sudo apt install mosquitto
   sudo systemctl start mosquitto
   
   # Use local broker
   python publisher.py --broker-host localhost
   ```

2. **Check network latency**:
   ```bash
   ping test.mosquitto.org
   ```

3. **Optimize QoS settings**:
   ```json
   {
     "broker": {
       "qos": 0
     }
   }
   ```

#### Issue: "High memory usage"
**Symptoms:**
- System becomes slow
- Applications use excessive RAM

**Solutions:**

1. **Clear tweet history**:
   - Use "Clear Tweets" button in subscriber
   - Restart applications periodically

2. **Reduce history limit**:
   ```json
   {
     "gui": {
       "message_history_limit": 50
     }
   }
   ```

3. **Monitor memory usage**:
   ```bash
   python tests/test_performance.py
   ```

### Configuration Issues

#### Issue: "Invalid configuration file"
**Symptoms:**
- "Could not load config file" warning
- Using default settings

**Solutions:**

1. **Validate JSON syntax**:
   ```bash
   python -c "import json; print(json.load(open('mqtt_config.json')))"
   ```

2. **Reset to defaults**:
   ```bash
   # Backup current config
   mv mqtt_config.json mqtt_config.json.backup
   
   # Create new default config
   python -c "from config_manager import ConfigManager; cm = ConfigManager(); cm.save_config()"
   ```

3. **Use command line override**:
   ```bash
   python publisher.py --broker-host test.mosquitto.org --broker-port 1883
   ```

## 🧪 Testing and Validation

### Validate System Health
```bash
# Run comprehensive tests
python tests/run_all_tests.py

# Test specific components
python tests/test_mqtt_client.py      # Core functionality
python tests/test_integration.py     # End-to-end flow
python tests/test_multi_client.py    # Multi-user scenarios
python tests/test_performance.py     # Performance metrics
```

### Manual Testing Checklist

1. **Basic Functionality**:
   - [ ] Publisher connects successfully
   - [ ] Subscriber connects successfully
   - [ ] Message published and received
   - [ ] Hashtag subscription works
   - [ ] Unsubscribe works

2. **Multi-User Testing**:
   - [ ] Multiple publishers to same hashtag
   - [ ] Multiple subscribers to same hashtag
   - [ ] Different hashtags work independently

3. **Error Handling**:
   - [ ] Graceful handling of broker disconnect
   - [ ] Input validation works
   - [ ] Automatic reconnection works

### Debug Mode

Enable verbose logging:
```python
# Add to beginning of publisher.py or subscriber.py
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📞 Getting Help

### Information to Collect

When reporting issues, include:

1. **System Information**:
   ```bash
   python --version
   pip list | grep paho-mqtt
   uname -a  # Linux/Mac
   ```

2. **Configuration**:
   ```bash
   cat mqtt_config.json
   ```

3. **Error Messages**:
   - Copy exact error text from GUI or console
   - Include timestamps if available

4. **Test Results**:
   ```bash
   python tests/run_all_tests.py > test_results.txt 2>&1
   ```

### Self-Help Resources

1. **Check logs**: Look at console output for error details
2. **Run tests**: Use test suite to identify specific issues
3. **Try minimal case**: Test with simple hashtag and message
4. **Check examples**: Refer to usage examples in README.md

### Reset to Clean State

If all else fails, reset everything:
```bash
# Stop all applications
pkill -f "python.*publisher"
pkill -f "python.*subscriber"

# Reset configuration
rm -f mqtt_config.json

# Reinstall dependencies
pip uninstall paho-mqtt -y
pip install -r requirements.txt

# Test basic functionality
python tests/test_mqtt_client.py
```
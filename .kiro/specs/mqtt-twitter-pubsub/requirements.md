# Requirements Document

## Introduction

This document specifies the requirements for a distributed Pub-Sub (Publish-Subscribe) application using the MQTT protocol that simulates a Twitter-like platform. The system enables users to post tweets with hashtags and subscribe to hashtags to receive real-time updates through graphical user interfaces.

## Glossary

- **MQTT_System**: The complete distributed publish-subscribe messaging system using MQTT protocol
- **Publisher_GUI**: The graphical user interface application for posting tweets
- **Subscriber_GUI**: The graphical user interface application for receiving tweets
- **MQTT_Broker**: The message broker server that handles message routing (e.g., test.mosquitto.org)
- **Tweet_Message**: A text message posted by a user containing username and content
- **Hashtag_Topic**: An MQTT topic representing a hashtag that users can subscribe to
- **Real_Time_Display**: The immediate presentation of received messages in the subscriber interface

## Requirements

### Requirement 1

**User Story:** As a user, I want to post tweets with hashtags through a GUI, so that I can share messages with subscribers of those hashtags.

#### Acceptance Criteria

1. THE Publisher_GUI SHALL provide input fields for username, tweet message, and hashtag
2. WHEN the user clicks the Publish Tweet button, THE MQTT_System SHALL publish the message to the MQTT_Broker using the hashtag as the topic
3. THE MQTT_System SHALL format published messages as "<username>: <tweet_message>"
4. THE Publisher_GUI SHALL connect to the same MQTT_Broker as subscribers
5. THE Publisher_GUI SHALL use consistent topic naming with the hashtag field

### Requirement 2

**User Story:** As a user, I want to subscribe to hashtags through a GUI, so that I can receive real-time tweets about topics I'm interested in.

#### Acceptance Criteria

1. THE Subscriber_GUI SHALL provide an input field for hashtag selection
2. WHEN the user clicks the Subscribe button, THE MQTT_System SHALL subscribe to the specified Hashtag_Topic on the MQTT_Broker
3. WHEN the user clicks the Unsubscribe button, THE MQTT_System SHALL unsubscribe from the specified Hashtag_Topic
4. THE Subscriber_GUI SHALL display received tweets in a Real_Time_Display area
5. THE MQTT_System SHALL show tweets immediately upon receipt without user intervention

### Requirement 3

**User Story:** As a user, I want to see tweets from multiple hashtags simultaneously, so that I can follow multiple topics at once.

#### Acceptance Criteria

1. THE Subscriber_GUI SHALL support subscription to multiple Hashtag_Topics simultaneously
2. THE Real_Time_Display SHALL show tweets from all subscribed hashtags in chronological order
3. WHEN a tweet is received from any subscribed hashtag, THE Subscriber_GUI SHALL display it immediately
4. THE MQTT_System SHALL maintain separate subscriptions for each Hashtag_Topic
5. THE Subscriber_GUI SHALL allow users to unsubscribe from individual hashtags without affecting other subscriptions

### Requirement 4

**User Story:** As a system administrator, I want the system to support multiple concurrent users, so that many people can use the platform simultaneously.

#### Acceptance Criteria

1. THE MQTT_System SHALL support multiple Publisher_GUI instances connecting to the same MQTT_Broker
2. THE MQTT_System SHALL support multiple Subscriber_GUI instances connecting to the same MQTT_Broker
3. WHEN multiple subscribers are subscribed to the same Hashtag_Topic, THE MQTT_System SHALL deliver published messages to all subscribers
4. THE MQTT_System SHALL handle concurrent connections without message loss
5. THE MQTT_System SHALL maintain message delivery reliability across multiple client connections

### Requirement 5

**User Story:** As a developer, I want the system to use standard MQTT protocol and GUI frameworks, so that it's maintainable and follows best practices.

#### Acceptance Criteria

1. THE MQTT_System SHALL use standard MQTT protocol for all message publishing and subscribing
2. THE Publisher_GUI SHALL be implemented using Tkinter or PyQt5 framework
3. THE Subscriber_GUI SHALL be implemented using Tkinter or PyQt5 framework
4. THE MQTT_System SHALL connect to either a public broker like test.mosquitto.org or a local Mosquitto broker
5. THE MQTT_System SHALL use consistent topic naming conventions between publisher and subscriber components
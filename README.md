# MQTT Xbox Controller Bluetooth Publisher

This project provides a Dockerized solution to connect an Xbox Wireless Controller via Bluetooth to a Linux system (like a Raspberry Pi), read its input events, and publish them to an MQTT broker.

## Features

*   **Bluetooth Connectivity:** Connects to an Xbox Wireless Controller via Bluetooth.
*   **Event Publishing:** Publishes controller button and axis events to a specified MQTT topic.
*   **Dockerized:** Easy deployment and management using Docker.
*   **Configurable:** MQTT broker details and controller name are configurable via environment variables.

## Prerequisites

*   A Linux system with Bluetooth capabilities (e.g., Raspberry Pi with Ubuntu 24.04).
*   Docker installed on your system.
*   An MQTT broker accessible from your system.
*   An Xbox Wireless Controller.

## Docker Setup and Usage

### 1. Build the Docker Image

Navigate to the project root directory (where `Dockerfile` is located) and build the Docker image:

```bash
docker build -t mqtt-xbox-controller .
```

### 2. Pair and Connect Your Xbox Controller

Before running the Docker container, you need to pair and connect your Xbox controller to the host Linux system. This process typically involves `bluetoothctl`.

**Important:** The controller *must* be paired and connected to the host system *before* starting the Docker container, as the container will access the already established input device.

### 2.1. Enable Bluetooth Service

Ensure the Bluetooth daemon is enabled and running:

```bash
sudo systemctl enable bluetooth
sudo systemctl start bluetooth
```

### 2.2. Connect Controller using `bluetoothctl`

`bluetoothctl` is a command-line tool for managing Bluetooth devices.

1.  **Run `bluetoothctl`**
    ```bash
    sudo bluetoothctl
    ```
    You will now see the `bluetoothctl` prompt (`[bluetooth]#`).

2.  **Set Controller to Pairing Mode**
    Press and hold the pairing button on your Xbox controller until the LED flashes rapidly.

3.  **Discover and Connect Device**
    In the `bluetoothctl` prompt, enter the following commands in order:

    ```bash
    # Turn on Bluetooth power.
    power on

    # Start device discovery.
    scan on
    ```
    Wait a moment, and devices like `Controller XX:XX:XX:XX:XX:XX Xbox Wireless Controller` should appear in the list. Copy this MAC address.

    ```bash
    # Stop device discovery.
    scan off

    # Attempt to pair with the copied MAC address.
    pair XX:XX:XX:XX:XX:XX

    # Set the connection as trusted for automatic reconnection in the future.
    trust XX:XX:XX:XX:XX:XX

    # Connect to the device.
    connect XX:XX:XX:XX:XX:XX
    ```
    If you see a "Connection successful" message, the connection was successful.

4.  **Exit `bluetoothctl`**
    ```bash
    exit
    ```

### 2.3. Verify Connection

Check if the controller is recognized as an input device. If the number of device files (`eventX`) increases after connecting the controller compared to before, it has been successfully recognized.

```bash
ls /dev/input/
```

### 3. Run the Docker Container

You need to run the Docker container with appropriate privileges and device mappings to access the Bluetooth input device.

```bash
docker run -d \
  --name mqtt-xbox-publisher \
  --privileged \
  -v /dev/input:/dev/input \
  -e MQTT_BROKER="your_mqtt_broker_address" \
  -e MQTT_PORT="1883" \
  -e MQTT_TOPIC="xbox/controller/events" \
  -e CONTROLLER_NAME="Xbox Wireless Controller" \
  mqtt-xbox-controller
```

**Explanation of parameters:**

*   `-d`: Runs the container in detached mode (in the background).
*   `--name mqtt-xbox-publisher`: Assigns a name to your container for easy management.
*   `--privileged`: Grants the container extended privileges, which might be necessary for accessing `/dev/input` devices. Use with caution.
*   `-v /dev/input:/dev/input`: Mounts the host's `/dev/input` directory into the container, allowing the container to see the controller's input events.
*   `-e MQTT_BROKER="..."`: Sets the MQTT broker address. Replace `"your_mqtt_broker_address"` with your broker's IP or hostname. If connecting to an MQTT broker on the host machine, refer to the "Example: Connecting to a Host's Localhost MQTT Broker" section below for specific instructions.
*   `-e MQTT_PORT="..."`: Sets the MQTT broker port (default is 1883).
*   `-e MQTT_TOPIC="..."`: Sets the MQTT topic where events will be published.
*   `-e CONTROLLER_NAME="..."`: Sets the name of your Xbox controller. You can find this name by running `python app.py` directly on the host or by checking `bluetoothctl` output. The default is "Xbox Wireless Controller".

#### Optional MQTT Authentication

If your MQTT broker requires authentication, you can provide the username and password using additional environment variables:

```bash
docker run -d \
  --name mqtt-xbox-publisher \
  --privileged \
  -v /dev/input:/dev/input \
  -e MQTT_BROKER="your_mqtt_broker_address" \
  -e MQTT_USERNAME="your_mqtt_username" \
  -e MQTT_PASSWORD="your_mqtt_password" \
  mqtt-xbox-controller
```

#### Example: Connecting to a Host's Localhost MQTT Broker

If your MQTT broker is running on the host machine and you want the Docker container to connect to it, you can use `--network host` (for Linux hosts, use with caution) or `host.docker.internal` (for Docker Desktop and some Linux setups).

```bash
docker run -d \
  --name mqtt-xbox-publisher \
  --privileged \
  --network host \
  -v /dev/input:/dev/input \
  -e MQTT_BROKER="localhost" \
  -e MQTT_PORT="1883" \
  -e MQTT_TOPIC="xbox/controller/events" \
  -e CONTROLLER_NAME="Xbox Wireless Controller" \
  mqtt-xbox-controller
```

### 4. Verify Operation

You can check the container logs to ensure it's running correctly and publishing events:

```bash
docker logs mqtt-xbox-publisher
```

You should see messages indicating connection to the MQTT broker and published events when you interact with the controller.

To subscribe to the MQTT topic and see the messages, you can use an MQTT client (e.g., `mosquitto_sub`):

```bash
mosquitto_sub -h your_mqtt_broker_address -t xbox/controller/events -v
```

## MQTT Topic and Payload Format

Events are published to the configured `MQTT_TOPIC` (default: `xbox/controller/events`) as JSON strings.

### Button Event Example

```json
{
    "type": "button",
    "code": 304,
    "key": "BTN_A",
    "state": "pressed"
}
```

*   `type`: "button"
*   `code`: The scancode of the button.
*   `key`: The human-readable name of the button (e.g., "BTN_A", "BTN_X").
*   `state`: "pressed" or "released".

### Axis Event Example (Joystick/Trigger)

```json
{
    "type": "axis",
    "code": 0,
    "axis": "ABS_X",
    "value": 128
}
```

*   `type`: "axis"
*   `code`: The code of the axis (e.g., 0 for ABS_X, 1 for ABS_Y).
*   `axis`: The human-readable name of the axis (e.g., "ABS_X", "ABS_Y", "ABS_RZ" for right trigger).
*   `value`: The current value of the axis.

## Configuration

The following environment variables can be set to configure the application:

*   `MQTT_BROKER`: The hostname or IP address of your MQTT broker (default: `localhost`).
*   `MQTT_PORT`: The port of your MQTT broker (default: `1883`).
*   `MQTT_TOPIC`: The MQTT topic to publish events to (default: `xbox/controller/events`).
*   `MQTT_USERNAME`: (Optional) Username for MQTT broker authentication.
*   `MQTT_PASSWORD`: (Optional) Password for MQTT broker authentication.
*   `CONTROLLER_NAME`: The name of the Xbox controller as recognized by `evdev` (default: `Xbox Wireless Controller`).

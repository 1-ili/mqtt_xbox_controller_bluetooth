import os
import time
import json
from evdev import InputDevice, categorize, ecodes, list_devices
import paho.mqtt.client as mqtt

# --- Settings (Environment Variables or Defaults) ---
MQTT_BROKER = os.environ.get("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", 1883))
MQTT_TOPIC = os.environ.get("MQTT_TOPIC", "xbox/controller/events")
MQTT_USERNAME = os.environ.get("MQTT_USERNAME")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD")
CONTROLLER_NAME = os.environ.get("CONTROLLER_NAME", "Xbox Wireless Controller")

# --- Function Definitions ---
def find_controller(device_name):
    """Finds a controller device with the specified name."""
    print("Searching for available input devices...")
    devices = [InputDevice(path) for path in list_devices()]
    for device in devices:
        print(f"- Device: {device.path}, Name: {device.name}")
        if device_name in device.name:
            print(f"\nController '{device.name}' found at {device.path}.\n")
            return device
    return None

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("Successfully connected to MQTT broker.")
    else:
        print(f"MQTT connection failed, code: {rc}")

def main():
    """Main logic"""
    # MQTT Client Setup
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect

    # If ID/Password are set in environment variables, apply them to the client
    if MQTT_USERNAME:
        print("Setting MQTT username and password.")
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    
    print(f"Attempting to connect to MQTT broker ({MQTT_BROKER}:{MQTT_PORT})...")
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start() # Handle network traffic in the background
    except Exception as e:
        print(f"Could not connect to MQTT broker: {e}")
        return

    # Find Controller
    device = None
    while device is None:
        device = find_controller(CONTROLLER_NAME)
        if device is None:
            print(f"Controller '{CONTROLLER_NAME}' not found. Retrying in 5 seconds.")
            time.sleep(5)

    # Read Controller Events and Publish to MQTT
    try:
        for event in device.read_loop():
            payload = None
            if event.type == ecodes.EV_KEY: # Button event
                key_event = categorize(event)
                payload = {
                    "type": "button",
                    "code": key_event.scancode,
                    "key": ecodes.KEY[key_event.scancode] if key_event.scancode in ecodes.KEY else 'UNKNOWN',
                    "state": "pressed" if key_event.keystate == 1 else "released"
                }
            elif event.type == ecodes.EV_ABS: # Joystick or trigger event
                abs_event = categorize(event)
                payload = {
                    "type": "axis",
                    "code": abs_event.event.code,
                    "axis": ecodes.ABS[abs_event.event.code],
                    "value": abs_event.event.value
                }

            if payload:
                # Publish message in JSON format
                client.publish(MQTT_TOPIC, json.dumps(payload))
                print(f"Published: {json.dumps(payload)}")

    except (IOError, OSError) as e:
        print(f"Controller disconnected: {e}")
    except KeyboardInterrupt:
        print("\nExiting program.")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
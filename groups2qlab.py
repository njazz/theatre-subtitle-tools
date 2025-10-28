import sys
from pythonosc.udp_client import SimpleUDPClient
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer
from threading import Thread
from pathlib import Path
import json
import time

# --- QLab connection ---
QLAB_HOST = "127.0.0.1"
QLAB_PORT = 53000
LOCAL_PORT = 53001  # QLab sends replies here

# --- Configurable OSC namespace ---
QLAB_PREFIX = "subtitles"  

# --- Input text file ---
INPUT_TXT = "groups.txt"

client = SimpleUDPClient(QLAB_HOST, QLAB_PORT)

# Shared storage for replies
last_reply = {"cue_id": None}


# -------------------------------
# Reply receiver
# -------------------------------
def handle_reply(address, *args):
    """Handle any /reply message from QLab."""
    if not args:
        return

    try:
        data = json.loads(args[0])
        cue_id = data["data"] #data.get("data", {})#.get("cue_id")
        if cue_id:
            last_reply["cue_id"] = cue_id
            print(f"🔁 Got cue ID: {cue_id}")
    except Exception as e:
        print(f"⚠️ Failed to parse reply {args}: {e}")


def start_reply_server():
    dispatcher = Dispatcher()
    dispatcher.map("/reply/*", handle_reply)
    server = BlockingOSCUDPServer(("127.0.0.1", LOCAL_PORT), dispatcher)
    print(f"Listening for QLab replies on UDP {LOCAL_PORT}...")
    server.serve_forever()


# -------------------------------
# QLab communication
# -------------------------------
def send_and_wait_for_id(msg, args):
    """Send message to QLab and wait for the /reply with cue_id."""
    last_reply["cue_id"] = None
    client.send_message(msg, args)

    # Wait up to 1s for reply
    for _ in range(20):
        if last_reply["cue_id"]:
            return last_reply["cue_id"]
        time.sleep(0.05)
    print(f"⚠️ Timeout waiting for cue ID for {msg}")
    return None


def parse_cue_file(path):
    """Parse text format into a structured cue list."""
    groups = []
    current_group = None

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("GROUP "):
                group_name = line[len("GROUP "):].strip()
                current_group = {"name": group_name, "subcues": []}
                groups.append(current_group)
            elif line.startswith("-") and current_group:
                parts = line[1:].strip().split(maxsplit=1)
                if len(parts) == 2:
                    prewait = float(parts[0])
                    name = parts[1]
                    current_group["subcues"].append({"prewait": prewait, "name": name})
                else:
                    print(f"⚠️ Skipping malformed line: {line}")
            else:
                print(f"⚠️ Ignoring unexpected line: {line}")

    return groups


def send_to_qlab(groups):
    """Send group and subcues to QLab via OSC."""
    cue_idx = 0
    group_idx = 0

    qlab_idx = 1

    for group in groups:
        group_name = group["name"]
        subcues = group["subcues"]

        # Create group cue and get ID
        parent_cue_id = send_and_wait_for_id(f"/workspace/{QLAB_PREFIX}/new", ["group"])
        # client.send_message(f"/cue_id/{parent_cue_id}/name", group_name)
        client.send_message(f"/cue/{qlab_idx}/name", group_name)

        print(f"Created group: {group_name} (id={parent_cue_id})")

        # Create subcues
        for sub in subcues:
            cue_idx += 1 
            qlab_idx += 1           

            prewait = sub["prewait"]
            sub_name = sub["name"]

            this_cue_id = send_and_wait_for_id(f"/workspace/{QLAB_PREFIX}/new", ["network"])

            # client.send_message(f"/cue_id/{this_cue_id}/name", sub_name)
            # client.send_message(f"/cue_id/{this_cue_id}/customString", f"/goTo {cue_idx-1}")
            # client.send_message(f"/cue_id/{this_cue_id}/preWait", prewait)

            osc_idx = sub_name.split(" ")[0]

            client.send_message(f"/cue/{qlab_idx}/name", sub_name)
            client.send_message(f"/cue/{qlab_idx}/customString", "/goTo "+str(osc_idx))
            client.send_message(f"/cue/{qlab_idx}/preWait", prewait)

            # Move under parent group
            send_and_wait_for_id(f"/workspace/{QLAB_PREFIX}/move/{this_cue_id}", [qlab_idx, parent_cue_id])

            print(f"  → Subcue: {sub_name} (preWait={prewait:.2f}, id={this_cue_id})")

            

        group_idx += 1
        qlab_idx += 1


# -------------------------------
# Main
# -------------------------------
def main():
    if len(sys.argv) < 3:
        print("Usage: python groups2qlab.py <groups.txt> <qlab_project_name>")
        sys.exit(1)

    INPUT_TXT = Path(sys.argv[1])
    QLAB_PREFIX = Path(sys.argv[2])

    # Start OSC reply listener in background
    server_thread = Thread(target=start_reply_server, daemon=True)
    server_thread.start()

    groups = parse_cue_file(INPUT_TXT)
    print(f"Found {len(groups)} groups")
    send_to_qlab(groups)


if __name__ == "__main__":
    main()

import sys
from pythonosc.udp_client import SimpleUDPClient
from pathlib import Path
import shlex

# QLab host and port
QLAB_HOST = "127.0.0.1"
QLAB_PORT = 53000

INPUT_RPP = "project.rpp"

client = SimpleUDPClient(QLAB_HOST, QLAB_PORT)

def parse_rpp(rpp_path):
    """Extract markers (robust) and items (old logic) from first track."""
    markers = []
    items = []

    with open(rpp_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    in_track = False
    track_count = 0
    current_item = None

    for line in lines:
        line = line.rstrip()

        # --- Track handling ---
        if line.startswith("<TRACK"):
            track_count += 1
            in_track = track_count == 1
            continue

        # --- Marker parsing (robust) ---
        if "MARKER" in line:
            lexer = shlex.shlex(line, posix=True)
            lexer.whitespace_split = True
            tokens = list(lexer)
            if len(tokens) >= 4 and tokens[0] == "MARKER":
                idx = int(tokens[1])
                pos = float(tokens[2])
                name = tokens[3].strip('"')
                markers.append({"idx": idx, "pos": pos, "name": name})

        # --- Item parsing (for first track) ---
        if in_track:
            if line.startswith("<ITEM"):
                current_item = {"start": None, "end": None}
                continue
            if current_item and line.startswith("POSITION"):
                parts = line.split()
                if len(parts) >= 2:
                    current_item["start"] = float(parts[1])                            
            if current_item and line.startswith("LENGTH"):
                parts = line.split()
                if len(parts) >= 2:
                    current_item["length"] = float(parts[1])
                    current_item["end"] = current_item["start"] + current_item["length"]
                    items.append(current_item)
                    current_item = None

    return markers, items


def parse_rpp_old(rpp_path):
    """Extract markers and items from the first track of a REAPER project."""
    markers = []
    items = []

    with open(rpp_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    in_track = False
    track_count = 0
    current_item = None

    for line in lines:
        line = line.strip()

        # Detect start of a track
        if line.startswith("<TRACK"):
            track_count += 1
            in_track = track_count == 1
            continue

        if in_track:
            if line.startswith("<ITEM"):
                current_item = {"start": None, "end": None, "name": ""}
                continue

            if current_item and line.startswith("POSITION"):
                parts = line.split()
                if len(parts) >= 2:
                    current_item["start"] = float(parts[1])

            

            if current_item and line.startswith("LENGTH"):
                parts = line.split()
                if len(parts) >= 2:
                    current_item["length"] = float(parts[1])
                    current_item["end"] = current_item["start"] + current_item["length"]
                    

            if current_item and line.startswith("NAME"):
                parts = line.split()
                current_item["name"] = " ".join(parts[1:])
                # print(line)

                items.append(current_item)
                current_item = None 

            # print("'"+line+"'", current_item, line.startswith("NAME"))

            # Track markers
            if line.startswith("MARKER"):
                parts = line.split()
                idx = int(parts[1])
                pos = float(parts[2])
                name = " ".join(parts[3:]).strip('"')
                markers.append({"idx": idx, "pos": pos, "name": name})

    return markers, items


def find_item_group(pos, items):
    """Return the item this position belongs to, or None."""
    for item in items:
        if item["start"] <= pos <= item.get("end", item["start"]):
            return item
    return None


def export_grouped_text(markers, items, output_path):
    """
    Output special text format:
    - If no item contains a marker: output marker as empty group
    - If marker is within an item: output under that item's group
      with marker times relative to item start.
    """
    groups = {}

    for marker in markers:
        item = find_item_group(marker["pos"], items)
        if item:
            group_name = f"{item['name']}"  # or could be a named field if available
            rel_pos = marker["pos"] - item["start"]
            groups.setdefault(group_name, []).append((rel_pos, marker["name"]))
        else:
            # Standalone marker → empty group
            groups.setdefault(marker["name"], [])

    # --- Write to file ---
    with open(output_path, "w", encoding="utf-8") as f:
        for group_name, elements in groups.items():
            f.write(f"GROUP {group_name}\n")
            if elements:
                for rel_pos, name in sorted(elements):
                    f.write(f"- {rel_pos:.3f} {name}\n")
            f.write("\n")

    print(f"Exported grouped data to {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: python reaper2groups.py <project.rpp> <groups.txt>")
        sys.exit(1)

    INPUT_RPP = Path(sys.argv[1])
    out_file = Path(sys.argv[2])

    markers, _ = parse_rpp(INPUT_RPP)
    _, items = parse_rpp_old(INPUT_RPP)
    # items = items_old  # use old logic for items

    print(f"Found {len(markers)} markers and {len(items)} items")

    export_grouped_text(markers, items, out_file)


if __name__ == "__main__":
    main()

import sys
import shlex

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


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python parse_reaper_markers.py <path_to_rpp>")
        sys.exit(1)

    markers, items = parse_rpp(sys.argv[1])
    print("Markers:")
    for m in markers:
        print(f"  {m['idx']}: {m['name']} @ {m['pos']}")


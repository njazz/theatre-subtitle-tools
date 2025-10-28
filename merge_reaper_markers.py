import sys
import shlex
from parse_reaper_markers import parse_rpp

def merge_markers_and_tracks(file1, file2, out_file):
    # --- Parse both RPPs ---
    markers1, _ = parse_rpp(file1)
    markers2, _ = parse_rpp(file2)

    # Build lookup of name -> position from file1
    pos_map = {m["name"]: m["pos"] for m in markers2}

    # print(pos_map)

    with open(file2, "r", encoding="utf-8") as f:
        lines2 = f.readlines()

    # --- Read all tracks from file1 ---
    with open(file1, "r", encoding="utf-8") as f:
        content1 = f.read()

    # Extract all <TRACK ... > ... </TRACK> blocks
    tracks1 = []
    in_track = False
    current_track = []

    for line in content1.splitlines():
        if line.startswith("<TRACK"):
            in_track = True
            current_track = [line]
        elif in_track and line.startswith(">"):
            current_track.append(line)
            tracks1.append("\n".join(current_track))
            in_track = False
        elif in_track:
            current_track.append(line)

    # --- Modify markers in file2 ---
    new_lines = []
    for line in lines2:
        if "MARKER" in line:
            lexer = shlex.shlex(line, posix=True)
            lexer.whitespace_split = True
            tokens = list(lexer)
            if len(tokens) >= 4 and tokens[0] == "MARKER":
                name = tokens[3].strip('"')
                if name in pos_map:
                    # print(name)
                
                    # Replace the position     
                    # print(tokens[2])               
                    tokens[2] = str(pos_map[name])
                    # print(tokens[2])

                    line = " ".join(tokens) + "\n"
        new_lines.append(line)

    # --- Insert tracks from file1 before the end of file2 ---
    # REAPER files usually end with a single '>'
    # So we find the last '>' and insert before that
    insert_index = len(new_lines)
    for i in reversed(range(len(new_lines))):
        if new_lines[i].strip() == ">":
            insert_index = i
            break

    merged = new_lines[:insert_index] + [t + "\n" for t in tracks1] + new_lines[insert_index:]

    # --- Write output ---
    with open(out_file, "w", encoding="utf-8") as f:
        f.writelines(merged)

    print(f"✅ Merged file saved as: {out_file}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 4:
        print("Usage: python merge_reaper_markers.py <file1.rpp> <file2.rpp> <out.rpp>")
        sys.exit(1)

    merge_markers_and_tracks(sys.argv[1], sys.argv[2], sys.argv[3])


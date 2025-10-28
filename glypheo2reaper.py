import sys
from pathlib import Path

def parse_cues(text):
    cues = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.strip().split('\t', 1)
        if len(parts) == 2:
            number, name = parts
        else:
            number, name = parts[0], ""
        cues.append((number.strip(), name.strip()))
    return cues

    """
        "  RENDER_QUEUED 0",
        "  RENDER_TAILFLAG 0",
        "  RENDER_STARTPOS 0",
        "  RENDER_ENDPOS 0",
        "  RENDER_CHANNELS 2",
    """

def generate_reaper_project(cues, spacing_seconds=30.0):
    header = [
        "<REAPER_PROJECT 0.1 \"6.82/x64\" 16777216",
        "  RIPPLE 0",
        "  GROUPOVERRIDE 0 0 0",
        "  AUTOXFADE 1",
        "  TEMPO 120 4 4",
        "  RENDER_FILE \"\"",
        "  RENDER_PATTERN \"\"",
        "  RENDER_FMT 0 2 44100",
        "  RENDER_DITHER 0",
        "  RENDER_RANGE 0",
        "  MASTER_NCH 2 0",
        "  MASTER_VOLUME 1 0",
        "  MASTER_FX 1",
        "  MASTER_SEL 0"
    ]
    footer = ["<TRACK {C9E8F274-A000-4E5D-8AE5-91D94A841A2E}",
              "  NAME \"Track 1\"",
              "  VOLPAN 1 0 -1 -1 1",
              "  MUTESOLO 0 0 0",
              "  ISBUS 0 0",
              "  PEAKCOL 16576",
              "  BEAT -1",
              "  <ITEM",
              "  >",
              ">",
              ">"]

    # Build marker list
    marker_lines = []
    for i, (num, name) in enumerate(cues, start=1):
        pos = (i - 1) * spacing_seconds
        marker_name = f"{num} {name}".strip()
        marker_lines.append(f"  MARKER {i} {pos:.6f} \"{marker_name}\" 0 0")

    return "\n".join(header + marker_lines + footer + ["<EXTENSIONS", ">", ">"])

def main():
    if len(sys.argv) < 3:
        print("Usage: python glypheo_to_reaper.py <cues.txt> <output.rpp>")
        sys.exit(1)

    cue_file = Path(sys.argv[1])
    out_file = Path(sys.argv[2])

    text = cue_file.read_text(encoding="utf-8")
    cues = parse_cues(text)

    project = generate_reaper_project(cues)

    out_file.write_text(project, encoding="utf-8")
    print(f"✅ Wrote REAPER project with {len(cues)} markers to {out_file}")

if __name__ == "__main__":
    main()

"""Convert native NDJSON position frames to viewer JSON with bounded memory."""
import argparse
import json
import math
import os
from pathlib import Path
import tempfile

def convert(source, destination, names):
    if not names or len(set(names)) != len(names):
        raise ValueError("Body names must be nonempty and unique")
    destination = Path(destination)
    count = 0
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False) as out:
            temporary = out.name
            out.write('{"names":')
            json.dump(names, out)
            out.write(',"frames":[')
            with open(source, encoding="utf-8") as inp:
                for line in inp:
                    if not line.strip():
                        continue
                    frame = json.loads(line)
                    if not isinstance(frame, list) or len(frame) != len(names):
                        raise ValueError(f"Invalid frame {count}")
                    for xyz in frame:
                        if not isinstance(xyz, list) or len(xyz) != 3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in xyz):
                            raise ValueError(f"Invalid coordinate in frame {count}")
                    if count:
                        out.write(",")
                    json.dump(frame, out, allow_nan=False, separators=(",",":"))
                    count += 1
            if not count:
                raise ValueError("No frames")
            out.write("]}")
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary)
    return count

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    print(f"Converted {convert(args.source,args.destination,args.names)} frames")

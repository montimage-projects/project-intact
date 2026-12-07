import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np

LINE_RE = re.compile(
    r"""
    ^\s*
    \((?P<timestamp>[0-9]+\.[0-9]+)\)\s+   # e.g., (000.000000)
    (?P<iface>\w+)\s+                      # e.g., can0
    (?P<can_id>[0-9A-Fa-f]+)\s+           # arbitration ID (hex), standard or extended
    \[(?P<dlc>\d+)\]\s*                   # [8]
    (?P<data>(?:[0-9A-Fa-f]{2}(?:\s+|$))*)  # bytes like "1E 00 F0 00 ..."
    """,
    re.VERBOSE,
)

@dataclass
class CanFrame:
    delta_time: float # Time since previous frame in seconds
    iface: str # Interface name, e.g., can1
    can_id: int # Arbitration ID as integer
    can_id_hex: str # Arbitration ID as hex string
    is_extended: bool # Indicates if the ID is extended (29-bit)
    dlc: int # Data Length Code
    data: bytes # Payload bytes

def parse_can_line(line: str) -> Optional[CanFrame]:
    """
    Parse a candump-like line with timestamps:
      (000.000000)  can0  15D   [8]  1E 00 F0 00 00 40 06 B6
    Returns None if the line doesn't match.
    """
    m = LINE_RE.match(line)
    if not m:
        return None
    delta_time = float(m.group("timestamp"))
    iface = m.group("iface")
    can_id_hex = m.group("can_id")
    can_id = int(can_id_hex, 16)

    dlc = int(m.group("dlc"))
    data_str = m.group("data").strip()

    # Extract byte tokens (robust to extra spaces)
    byte_tokens = re.findall(r"[0-9A-Fa-f]{2}", data_str)
    data_bytes = bytes(int(b, 16) for b in byte_tokens)

    # DLC can sometimes disagree with provided bytes; keep both but do not crash
    # We'll store full parsed bytes; you can later truncate/pad to dlc if needed.
    is_extended = len(can_id_hex) > 3  # common heuristic: >11-bit display length

    return CanFrame(
        delta_time=delta_time,
        iface=iface,
        can_id=can_id,
        can_id_hex=can_id_hex.lower(),
        is_extended=is_extended,
        dlc=dlc,
        data=data_bytes,
    )

def parse_can_file(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    rows = []
    bad_lines = 0

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f, start=1):
            line = line.rstrip("\n")
            frame = parse_can_line(line)
            if frame is None:
                # Skip empty lines or non-frame noise, but count unexpected content
                if line.strip():
                    bad_lines += 1
                continue

            rows.append(
                {
                    "line_no": i,
                    "delta_time": frame.delta_time,
                    "iface": frame.iface,
                    "can_id": frame.can_id,
                    "can_id_hex": frame.can_id_hex,
                    "is_extended": frame.is_extended,
                    "dlc": frame.dlc,
                    "n_bytes_parsed": len(frame.data),
                    "data_hex": frame.data.hex(),  # compact: "00494419d2575657"
                }
            )

    df = pd.DataFrame(rows)
    df.attrs["bad_lines"] = bad_lines
    return df

def quick_stats(df: pd.DataFrame, name: str = "dataset") -> None:
    if df.empty:
        print(f"[{name}] No frames parsed.")
        return

    total = len(df)
    uniq_ids = df["can_id"].nunique()
    ext_ratio = df["is_extended"].mean()
    duration = df["delta_time"].sum() if len(df) > 0 else 0.0
    id_entropy = compute_id_entropy(df)

    print(f"[{name}] frames parsed: {total}")
    print(f"[{name}] unique CAN IDs: {uniq_ids}")
    print(f"[{name}] extended ID ratio: {ext_ratio:.3f}")
    print(f"[{name}] ID entropy: {id_entropy:.3f}")
    print(f"[{name}] duration: {duration:.2f} seconds")
    if "iface" in df:
        print(f"[{name}] interfaces: {sorted(df['iface'].unique().tolist())}")
    bad = df.attrs.get("bad_lines", 0)
    print(f"[{name}] non-empty lines not parsed: {bad}")

def datahex_to_bytes(data_hex: str) -> bytes:
    # "00494419d2575657" -> b"\x00\x49\x44..."
    return bytes.fromhex(data_hex)

def payload_pretty(data: bytes) -> str:
    hex_part = " ".join(f"{b:02X}" for b in data)
    ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in data)
    return f"{hex_part:<23} |{ascii_part}|"

def show_frames(df: pd.DataFrame, n: int = 10, title: str = "") -> None:
    if title:
        print(f"\n=== {title} (showing {n}) ===")

    sample = df.head(n).copy()  # or df.sample(n, random_state=0)
    for _, r in sample.iterrows():
        data = datahex_to_bytes(r["data_hex"])
        print(
            f"line={r['line_no']:>5}  iface={r['iface']}  "
            f"id=0x{r['can_id']:X} ({'ext' if r['is_extended'] else 'std'})  "
            f"dlc={r['dlc']}  bytes={r['n_bytes_parsed']}  "
            f"{payload_pretty(data)}"
        )

def compute_id_entropy(df):
    probs = df["can_id"].value_counts(normalize=True)
    entropy = -(probs * np.log2(probs)).sum()
    return entropy
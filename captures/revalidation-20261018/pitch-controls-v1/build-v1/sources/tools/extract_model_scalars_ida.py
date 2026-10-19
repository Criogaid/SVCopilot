"""Read-only IDA MCP extraction of seven scalar getter bodies and trampolines."""
from pathlib import Path
import json
from extract_scalar_boundaries_ida import capture as scalar_capture, METHODS


def capture(db, output):
    # Reuse the reviewed bounded extractor; add Track.isBounced to its catalogue.
    # This does not assign an ABI from an inherited function name or IDA type.
    METHODS["trackBounced"] = "Track.isBounced"
    return scalar_capture(db, output)

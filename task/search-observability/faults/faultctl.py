#!/usr/bin/env python3
"""faultctl - switch searchobs fault scenarios for local verification.

State is a JSON file (default: $SEARCHOBS_FAULT_STATE or faults/fault_state.json).
Usage: python faults/faultctl.py set <scenario> <on|off> | list | reset
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("SEARCHOBS_FAULT_STATE") or os.path.join(HERE, "fault_state.json")

DEFAULTS = {
    "index_lag": False,
    "cache_breakdown": False,
    "ranker_timeout": False,
    "synonym_pollution": False,
    "zero_result_storm": False,
    "query_log_leak": False,
}


def read():
    try:
        with open(STATE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    out = dict(DEFAULTS)
    out.update(data)
    return out


def write(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, sort_keys=True)


def main():
    args = sys.argv[1:]
    cur = read()
    if not args or args[0] == "list":
        print(json.dumps(cur, sort_keys=True))
        return 0
    if args[0] == "reset":
        write(dict(DEFAULTS))
        print("reset")
        return 0
    if args[0] == "set" and len(args) == 3:
        name, val = args[1], args[2].lower() in ("1", "on", "true", "yes")
        if name not in DEFAULTS:
            print("unknown scenario: " + name, file=sys.stderr)
            return 2
        cur[name] = val
        write(cur)
        print(json.dumps(cur, sort_keys=True))
        return 0
    print("usage: faultctl.py [list | reset | set <scenario> <on|off>]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

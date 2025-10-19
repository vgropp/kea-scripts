#!/usr/bin/env python3
import argparse
import difflib
from pathlib import Path
import re
import json
import json5
from rich.console import Console


def load_defaults(path="defaults.json"):
    defaults_path = Path(path)
    if not defaults_path.exists():
        raise FileNotFoundError(f"Defaults file not found: {defaults_path}")
    with open(defaults_path, "r", encoding="utf-8") as f:
        return json.load(f)


DEFAULTS = load_defaults()

def load_kea_config(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    start, end = text.find("{"), text.rfind("}")
    text = text[start:end+1]
    text = re.sub(r"#.*", "", text)
    text = re.sub(r"//.*", "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    return json5.loads(text)

def save_kea_config(path, data):
    with open(path, encoding="utf-8", errors="replace", mode="w") as f:
        json.dump(data, f, indent=2)

def create_host_entry(name, mac, ip):
    return {
        "hostname": name,
        "hw-address": mac,
        "ip-address": ip,
        "option-data": [
            {"space": "dhcp4", "name": "routers", "code": 3, "data": DEFAULTS["routers"]},
            {"space": "dhcp4", "name": "subnet-mask", "code": 1, "data": DEFAULTS["subnet-mask"]},
            {"space": "dhcp4", "name": "broadcast-address", "code": 28, "data": DEFAULTS["broadcast-address"]},
            {"space": "dhcp4", "name": "domain-name-servers", "code": 6, "data": DEFAULTS["domain-name-servers"]},
        ]
    }

def add_host(data, host):
    if "Dhcp4" not in data:
        raise ValueError("missing 'Dhcp4'-Sektion in config!")
    dhcp4 = data["Dhcp4"]
    if "reservations" not in dhcp4:
        dhcp4["reservations"] = []
    dhcp4["reservations"].append(host)

def show_diff_with_difflib(old_path, new_data):
    console = Console()

    with open(old_path, encoding="utf-8", errors="replace") as f:
        old_text = f.read()

    # dict → formatierten JSON-String
    new_text = json.dumps(new_data, indent=2)

    diff = difflib.unified_diff(
        old_text.splitlines(),
        new_text.splitlines(),
        fromfile=old_path,
        tofile=old_path + ".new",
        lineterm=""
    )

    for line in diff:
        if line.startswith('+') and not line.startswith('+++'):
            console.print(line, style="green")
        elif line.startswith('-') and not line.startswith('---'):
            console.print(line, style="red")
        elif line.startswith('@@'):
            console.print(line, style="cyan")
        else:
            console.print(line)

def ask_yes_no(prompt):
    while True:
        resp = input(prompt + " [y/n]: ").strip().lower()
        if resp in ("y", "yes"):
            return True
        elif resp in ("n", "no"):
            return False

def main():
    parser = argparse.ArgumentParser(description="Add a host entry to kea-dhcp4.conf")
    parser.add_argument("name", help="Hostname")
    parser.add_argument("mac", help="MAC address")
    parser.add_argument("ip", help="IP address")
    parser.add_argument("--config", default="/etc/kea/kea-dhcp4.conf", help="Path to kea-dhcp4.conf")
    args = parser.parse_args()

    data = load_kea_config(args.config)
    new_host = create_host_entry(args.name, args.mac, args.ip)
    add_host(data, new_host)

    print(f"\ndiff of changes for host {args.name} ({args.ip}):\n")
    show_diff_with_difflib(args.config, data)

    if ask_yes_no("\nPersist the changes?"):
        save_kea_config(args.config, data)
        print(f"host {args.name} ({args.ip}) added to {args.config}.")
    else:
        print("changes aborted")

if __name__ == "__main__":
    main()

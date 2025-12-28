#!/usr/bin/env python3
"""
OUI Lookup for Raspberry Pi
Uses the OUI Master Database static API

Repository: https://github.com/dagnazty/OUI-Master-Database
API Base: https://dagnazty.github.io/OUI-Master-Database/api/

Original database by Ringmast4r: https://github.com/Ringmast4r/OUI-Master-Database

Requirements:
    pip install requests

Usage:
    python3 rpi_oui_lookup.py                    # Run demo
    python3 rpi_oui_lookup.py 00:00:0C:12:34:56  # Lookup single MAC
    python3 rpi_oui_lookup.py --scan             # Scan local network (requires sudo)
"""

import requests
import json
import re
import sys
import subprocess
from functools import lru_cache
from typing import Optional, Dict, List, Tuple

# API Configuration
API_BASE = "https://dagnazty.github.io/OUI-Master-Database/api/"
CACHE_SIZE = 256  # Max number of prefix files to cache (256 = entire database)


@lru_cache(maxsize=CACHE_SIZE)
def fetch_prefix_data(prefix: str) -> Dict:
    """
    Fetch and cache OUI data for a given prefix.
    
    Args:
        prefix: Two-character hex prefix (00-FF)
        
    Returns:
        Dictionary of OUI -> entry data
    """
    url = f"{API_BASE}{prefix}.json"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            return {}  # No OUIs with this prefix
        print(f"HTTP error fetching {url}: {e}")
        return {}
    except requests.exceptions.RequestException as e:
        print(f"Error fetching {url}: {e}")
        return {}


def normalize_mac(mac: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Normalize MAC address to (prefix, OUI) format.
    
    Args:
        mac: MAC address in any format
             - 00:00:0C:12:34:56
             - 00-00-0C-12-34-56
             - 00000C123456
             - 00:00:0C (just OUI)
    
    Returns:
        Tuple of (prefix, oui) where:
        - prefix: First 2 hex characters (e.g., "00")
        - oui: Formatted OUI (e.g., "00:00:0C")
    """
    # Remove all non-hex characters and convert to uppercase
    clean = re.sub(r'[^0-9A-Fa-f]', '', mac).upper()
    
    if len(clean) < 6:
        return None, None
    
    # Get prefix (first 2 chars) and OUI (first 3 bytes formatted)
    prefix = clean[:2]
    oui = f"{clean[0:2]}:{clean[2:4]}:{clean[4:6]}"
    
    return prefix, oui


def lookup_oui(mac: str) -> Dict:
    """
    Look up manufacturer information for a MAC address.
    
    Args:
        mac: MAC address in any format
    
    Returns:
        Dictionary with:
        - found: bool - Whether the OUI was found
        - oui: str - Normalized OUI (XX:XX:XX)
        - manufacturer: str - Full manufacturer name
        - short_name: str - Abbreviated name
        - device_type: str - Device category
        - country: str - 2-letter country code
    """
    result = {
        'found': False,
        'oui': None,
        'manufacturer': None,
        'short_name': None,
        'device_type': None,
        'country': None
    }
    
    prefix, oui = normalize_mac(mac)
    if not prefix or not oui:
        return result
    
    result['oui'] = oui
    
    # Fetch the prefix file (cached after first request)
    data = fetch_prefix_data(prefix)
    
    if oui in data:
        entry = data[oui]
        result['found'] = True
        result['manufacturer'] = entry.get('m')
        result['short_name'] = entry.get('s')
        result['device_type'] = entry.get('t')
        result['country'] = entry.get('c')
    
    return result


def batch_lookup(macs: List[str]) -> List[Dict]:
    """
    Look up multiple MAC addresses efficiently.
    Groups by prefix to minimize API requests.
    
    Args:
        macs: List of MAC addresses
        
    Returns:
        List of lookup results
    """
    return [lookup_oui(mac) for mac in macs]


def get_arp_table() -> List[Tuple[str, str]]:
    """
    Get the local ARP table (requires network access).
    
    Returns:
        List of (IP, MAC) tuples
    """
    try:
        result = subprocess.run(
            ['arp', '-a'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        entries = []
        for line in result.stdout.split('\n'):
            # Parse different ARP output formats
            # Linux: hostname (192.168.1.1) at aa:bb:cc:dd:ee:ff
            # macOS: hostname (192.168.1.1) at aa:bb:cc:dd:ee:ff on en0
            match = re.search(r'\((\d+\.\d+\.\d+\.\d+)\)\s+at\s+([0-9a-fA-F:]+)', line)
            if match:
                ip = match.group(1)
                mac = match.group(2)
                if mac != '(incomplete)' and mac != 'ff:ff:ff:ff:ff:ff':
                    entries.append((ip, mac))
        
        return entries
    except Exception as e:
        print(f"Error getting ARP table: {e}")
        return []


def scan_local_network():
    """
    Scan local network and identify devices by manufacturer.
    """
    print("\n🔍 Scanning local network...")
    print("=" * 70)
    
    arp_entries = get_arp_table()
    
    if not arp_entries:
        print("No devices found in ARP table.")
        print("Try pinging devices first: ping -c 1 192.168.1.1")
        return
    
    print(f"Found {len(arp_entries)} device(s)\n")
    print(f"{'IP Address':<18} {'MAC Address':<20} {'Manufacturer':<30}")
    print("-" * 70)
    
    for ip, mac in arp_entries:
        result = lookup_oui(mac)
        manufacturer = result['manufacturer'] or 'Unknown'
        
        # Truncate long names
        if len(manufacturer) > 28:
            manufacturer = manufacturer[:25] + "..."
        
        print(f"{ip:<18} {mac:<20} {manufacturer:<30}")
    
    print("-" * 70)


def print_result(mac: str, result: Dict):
    """Pretty print a lookup result."""
    print("\n" + "=" * 50)
    print(f"MAC Address:  {mac}")
    print(f"OUI:          {result['oui']}")
    print("-" * 50)
    
    if result['found']:
        print(f"Manufacturer: {result['manufacturer']}")
        if result['short_name']:
            print(f"Short Name:   {result['short_name']}")
        if result['device_type']:
            print(f"Device Type:  {result['device_type']}")
        if result['country']:
            print(f"Country:      {result['country']}")
    else:
        print("Status:       NOT FOUND")
    
    print("=" * 50)


def demo():
    """Run demo lookups."""
    test_macs = [
        "00:00:0C:12:34:56",  # Cisco
        "3C:D9:2B:AA:BB:CC",  # HP
        "AC:DE:48:11:22:33",  # Private/Apple
        "24:18:C6:44:55:66",  # Espressif (ESP32)
        "B8:27:EB:AA:BB:CC",  # Raspberry Pi (older)
        "DC:A6:32:11:22:33",  # Raspberry Pi (Pi 4)
        "E4:5F:01:AA:BB:CC",  # Raspberry Pi (Pi 5)
        "28:CD:C1:00:11:22",  # Raspberry Pi (Pi Zero 2 W)
    ]
    
    print("\n" + "=" * 50)
    print("  OUI Master Database Lookup - Raspberry Pi Demo")
    print("=" * 50)
    
    for mac in test_macs:
        result = lookup_oui(mac)
        print_result(mac, result)
    
    print("\n--- Cache Statistics ---")
    print(f"Cache info: {fetch_prefix_data.cache_info()}")
    print("\nNote: After first lookup of each prefix, subsequent lookups are instant!")


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        
        if arg == '--scan':
            scan_local_network()
        elif arg == '--help' or arg == '-h':
            print(__doc__)
        else:
            # Treat as MAC address
            result = lookup_oui(arg)
            print_result(arg, result)
    else:
        demo()


if __name__ == "__main__":
    main()

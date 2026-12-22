#!/usr/bin/env python3

import subprocess
import json
import shutil
import ipaddress
import sys
import pyfiglet

def safe_input(prompt):
    try:
         return input(prompt).strip()

    except (EOFError, KeyboardInterrupt):
              print()
              raise SystemExit(0)

def banner ():
    title = pyfiglet.figlet_format('PATHLENS', font='slant')
    print(title.rstrip())
    print('\n       NETWORK PATH ANALYZER')
    print('         VERSION 1.0')

def is_no_response(h):
    """ A hop that didn't respond"""
    return h['host'] in ('???','unknown') or h['Loss%'] >= 100

def classify(h, is_last):
    """ What role this hop play in the path?"""
    if is_no_response(h):
       return "no response"
    if is_last:
       return "destination"
    try:
         addr = ipaddress.ip_address(h['host'])
    except ValueError:
           return 'hostname only'
    if addr.is_private:
       return 'private / local'
    return 'ISP / Backbone'

def health(h):
    """ Flag bad hops: high loss or jitter."""
    if is_no_response(h):
       return ""
    if h['Loss%'] > 5:
       return f'{h["Loss%"]:.0f}% loss!'
    if h['StDev'] > 20:
       return f' {h["StDev"]:.0f}ms jitter!'
    return ""

def run_mtr(target):
    if not shutil.which("mtr"):
       print("ERROR: mtr not installed -- run: sudo apt install mtr-tiny")
       return None

    command = ['mtr', '--report', '--report-cycles', '5', '--json', target]
    try:
         a = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError as e:
             print(f'ERROR: mtr failed (exit{e.returncode})')
             print("hint: mtr may need sudo - try: sudo python3 pathlens.py")
             return None
    except FileNotFoundError:
             print("ERROR: mtr not found")
             return None
    try:
         return json.loads(a.stdout)    

    except json.JSONDecodeError as e:
             print(f'JSON Parse Error: {e}')
             return None

def display(data):
    meta = data['report']['mtr']
    hubs = data['report']['hubs']

    print(f'\n Path {meta["src"]} -> {meta["dst"]}')
    print(f'        {meta["tests"]} probes/hop, {meta["psize"]}-byte packets')
    print()

    last_idx = len(hubs) - 1
    bad_hops = []
    rows = []
    for i, h in enumerate(hubs):
        if is_no_response(h):
           rows.append([str(h["count"]), "(no response)", "-", "-", "-", "no response", ""])
           continue

        role = classify(h, i == last_idx)
        flag = health(h)
        if flag:
           bad_hops.append((h["count"], h["host"], flag))
    
        rows.append([
        str(h["count"]),
        h["host"],
        f'{h["Avg"]:.1f}',
        f'{h["Loss%"]:.1f}',
        f'{h["StDev"]:.1f}',
        str(role),
        str(flag)
        ])

    headers = ["HOP", "HOST", "AVG (ms)", "LOSS %", "JITTER (ms)", "ROLE", "HEALTH"]
    width = []

    for i, head in enumerate(headers):
        max_data = max((len(row[i]) for row in rows), default=0)
        width.append(max(len(head), max_data))

    right_align = {0,2,3,4}

    def fmt_row(cells):
        out = []
        for i, cell in enumerate(cells):
            align = ">" if i in right_align else "<"
            out.append(f'{cell:{align}{width[i]}}')
        return "  ".join(out)

    header_line = fmt_row(headers)
    print(header_line)
    print("-" * len(header_line))
    for row in rows:
        print(fmt_row(row))

    print()

    if not bad_hops:
       print("route: stable - no significant loss or jitter")
    else:
          print(" problem hop!: ")
          for count, host, flag in bad_hops:
              print(f'    hop {count} ({host}): {flag}')


if __name__ == "__main__":
        banner()
        target = safe_input("ENTER A TARGET : ")
        if not target: 
           print("ERROR: no target given")
           sys.exit(1)

        print("\n TRACING......\n")
        data = run_mtr(target)
        if data is None:
           sys.exit(1)

        display(data)












































































































         


















































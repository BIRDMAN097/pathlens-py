# PathLens

A readable wrapper around `mtr` — shows every hop on the path to a target,
what each hop is, and where the path breaks.

Instead of a wall of IPs and three latency numbers per hop, PathLens labels
every hop (your router / private / ISP backbone / destination) and flags
the ones that are dropping packets or jittering.

---

## Quick start

### 1. Install the requirements

    sudo apt install mtr-tiny
    pip install pyfiglet colorama

### 2. Run it

    python3 pathlens.py

### 3. Enter a target

    ENTER A TARGET : 8.8.8.8

That's it. You get a table of every hop — and a summary of the problem hops
at the bottom.

---

## What you'll see

    HOP  HOST                     AVG (ms)  LOSS %  JITTER (ms)  ROLE              HEALTH
    -------------------------------------------------------------------------------------
      1  (no response)                  -       -            -  no response
      2  172.20.0.1                  25.3     0.0         24.4  private / local   24ms jitter!
      3  (no response)                  -       -            -  no response
      4  192.168.1.1                 25.9     0.0         17.5  private / local
     14  193.251.255.70              51.4    80.0          0.0  ISP / backbone   80% loss!
     17  dns.google                  54.8    40.0          8.4  destination      40% loss!

     problem hops:
        hop 2 (172.20.0.1):  24ms jitter!
        hop 14 (193.251.255.70):  80% loss!
        hop 17 (dns.google):  40% loss!

---

## How to read the output

### The header line

    Path: weezy-Latitude-5580 -> 8.8.8.8
          5 probes/hop, 64-byte packets

- **Path** — from your machine to the target
- **5 probes/hop** — mtr sends 5 packets to each hop. This is why loss % is
  always 0, 20, 40, 60, 80, 100 — each lost packet = 20%

### The columns

| Column | What it means |
|---|---|
| HOP | hop number along the path |
| HOST | IP or hostname of that hop. (no response) = the hop didn't reply — many routers block probes, that is normal |
| AVG (ms) | average latency to that hop |
| LOSS % | percentage of probes that didn't come back |
| JITTER (ms) | standard deviation of latency — how unstable the hop is |
| ROLE | what that hop is (see below) |
| HEALTH | a warning if the hop is bad |

### The ROLE column

| Role | Meaning |
|---|---|
| no response | the hop didn't answer — many routers disable ICMP for security. Not necessarily a problem |
| private / local | a private IP (10.x, 172.16-31.x, 192.168.x, 127.x) — your router, VPN, container network, ISP internal network |
| ISP / backbone | a public IP that is not the destination — your ISP or a backbone provider |
| destination | the last hop — the target you asked for |
| hostname only | a hop whose hostname could not be resolved to an IP |

### The HEALTH column

A warning appears when:

| Warning | Threshold | What it means |
|---|---|---|
| X% loss! | Loss% > 5 | packets are being dropped at this hop |
| Xms jitter! | StDev > 20 | latency is bouncing around at this hop |

No warning = the hop is within normal range.

### The problem hops summary

At the bottom, every flagged hop is listed again. That is the answer. If
the path is healthy, you will see:

    route: stable - no significant loss or jitter

---

## What to look for

### 1. Find the worst hop

Look for high LOSS % first — packet loss is the strongest signal. A hop with
80% loss is where the path is dying. A hop with 20% loss is noisy.

### 2. Look at where the jitter starts

If hops 1-5 are stable (jitter < 5ms) and hops 6-10 are 40ms+ jitter — the
instability starts at hop 6. The hops before it are fine.

### 3. Do not panic at (no response)

Many routers block ICMP/traceroute probes on purpose — that is normal. A
(no response) hop does NOT break the path — the path continues through to
the hops below it. If the destination responds, the path works.

What matters: whether the hops after a (no response) are healthy. If they
are, the missing hop is not a problem.

### 4. Private hops are normal for some setups

If you are on a VPN, in a container, or behind a router with multiple internal
hops — you will see many private / local hops (10.x, 172.x). That is normal —
it is your own network path before the traffic leaves.

---

## Common use cases

### My internet is slow

    python3 pathlens.py
    ENTER A TARGET : 8.8.8.8

Look at:
- Is the first hop (your router) low-latency? If it is 50ms+ jitter, your
  WiFi/router is the problem
- Where does the jitter start? The hop before the first high-jitter hop is
  the last good hop
- Is the destination losing packets? Then the problem is end-to-end

### Is this site down, or is my network broken

    python3 pathlens.py
    ENTER A TARGET : example.com

- Path reaches the destination → the site is reachable
- No hops at all / destination missing → DNS failed or the site is down
- Path dies partway → the problem is on the route

### Compare two destinations

Run pathlens twice with different targets — compare the jitter/loss patterns.
If both show problems at the same hop, that hop is your network problem.

---

## Requirements

- mtr — the tool PathLens wraps

      sudo apt install mtr-tiny

- Python 3
- pyfiglet + colorama — for the banner and colors

      pip install pyfiglet colorama

---

## What it wraps

    mtr --report --report-cycles 5 --json <target>

- --report — one-shot report (not the interactive live view)
- --report-cycles 5 — 5 probes per hop
- --json — JSON output (parseable)

PathLens parses the JSON, classifies each hop, checks health, and displays a
readable table. The mtr command does the actual measurement — PathLens makes
the output readable.

---

## Troubleshooting

**ERROR: mtr not installed** — install it:

    sudo apt install mtr-tiny

**ERROR: mtr failed (exit 1)** — mtr needs root on some systems. Try:

    sudo python3 pathlens.py

**mtr hangs / takes forever** — mtr is waiting on a hop that does not
respond. PathLens has a 120s timeout. If it still hangs, the target may be
unreachable — try a different target (e.g. 8.8.8.8).

**No hops at all** — the target might not resolve, or mtr could not reach it.
Try a different target.

**Colors do not show** — you are piping output (python3 pathlens.py | cat).
ANSI colors only render in a terminal. Run it normally.

---

## What I learned

- json.loads() on mtr --json — the hops are a list of dicts: count, host, Loss%, Avg, StDev
- mtr outputs "unknown" for some hops — treat it like "???" (no name resolved)
- ipaddress.ip_address() raises on hostnames — catch ValueError and label them
- The destination is the last hop, not necessarily the target IP
- Dynamic column widths — measure every cell, use max(header, data) per column
- sorted() by hop number with int() — strings sort wrong

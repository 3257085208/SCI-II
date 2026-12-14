"""SSH helper for the LEC-CloudTrace trial (shared password, no secrets logged)."""
import json, os, subprocess

BASE = "/Users/marknkx/Desktop/论文/lec-cloudtrace"
ASK = os.path.expanduser("~/.cache/lec-survey-askpass.sh")

NODES = {
    "LEC-005": dict(host="107.150.7.198", port=2828, relay=False, impl="perl"),
    "LEC-018": dict(host="147.224.255.117", port=2828, relay=False, impl="python"),
    "LEC-021": dict(host="161.153.61.101", port=2828, relay=False, impl="perl"),
    "LEC-038": dict(host="216.45.50.89", port=2828, relay=False, impl="perl"),
    "LEC-039": dict(host="217.156.67.170", port=2828, relay=False, impl="python"),
    "LEC-045": dict(host="2607:5300:60:614a::1000", port=22, relay=True, impl="python"),
    "LEC-056": dict(host="45.82.120.52", port=2828, relay=False, impl="python"),
    "LEC-058": dict(host="47.119.150.73", port=22, relay=False, impl="python"),
    "LEC-065": dict(host="8.218.123.217", port=22, relay=False, impl="python"),
    "LEC-069": dict(host="82.157.113.92", port=22, relay=False, impl="python"),
    "LEC-070": dict(host="84.8.250.80", port=2828, relay=False, impl="perl"),
    "LEC-073": dict(host="92.4.222.247", port=2828, relay=False, impl="perl"),
}

GROUPS = {
    "primary": ["LEC-018", "LEC-039", "LEC-045", "LEC-056", "LEC-058", "LEC-065", "LEC-069"],
    "fallback": ["LEC-005", "LEC-021", "LEC-038", "LEC-070", "LEC-073"],
}

def ssh_cmd(nid, command, stdin=None, timeout=120, batch=False):
    n = NODES[nid]
    env = dict(os.environ, DISPLAY=":0")
    opts = ["-o", "ConnectTimeout=12", "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
            "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=3"]
    if n["relay"]:
        opts += ["-o", "ProxyJump=nkx-relay"]
    opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
             "-o", "NumberOfPasswordPrompts=1"]
    env.update(SSH_ASKPASS=ASK, SSH_ASKPASS_REQUIRE="force")
    cmd = ["/usr/bin/ssh"] + opts + ["-p", str(n["port"]), "root@" + n["host"], command]
    p = subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout, env=env)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

def put(nid, remote_path, local_file, timeout=120):
    with open(local_file, "rb") as f:
        data = f.read()
    q = "mkdir -p $(dirname %s) && cat > %s" % (remote_path, remote_path)
    rc, so, se = ssh_cmd(nid, q, stdin=data, timeout=timeout)
    return rc, se

def get(nid, remote_path, timeout=180):
    return ssh_cmd(nid, "base64 -w0 %s 2>/dev/null || base64 %s" % (remote_path, remote_path), timeout=timeout)

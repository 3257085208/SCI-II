#!/bin/sh
echo "@PORTS"
ss -Hltnp 2>/dev/null | awk '{print $4"|"$6}' | sed 's/  */ /g'
echo "@UNITS"
systemctl list-units --type=service --state=running --no-legend --no-pager 2>/dev/null | awk '{print $1}' | tr '\n' ','

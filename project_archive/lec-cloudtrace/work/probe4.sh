perl -MPOSIX -e 'print "posix_ok\n"; my $t=eval { POSIX::clock_gettime(1) }; print "monotonic=", (defined $t ? $t : "undef"), "\n"; my $r=eval { POSIX::clock_gettime(0) }; print "realtime=", (defined $r ? $r : "undef"), "\n";' 2>&1 | head -5
perl -e 'select(undef,undef,undef,0.1); print "sleep_ok\n"' 2>&1 | head -2
perl -e 'open my $f,"<","/proc/uptime"; my $l=<$f>; my @p=split /\s+/,$l; print "uptime=$p[0]\n";'
perl -e 'my $s=12345; for(1..5){ $s=($s*1103515245+12345)&0xFFFFFFFF } printf "lcg=%08x\n", $s;'
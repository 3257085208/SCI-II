use strict;
use warnings;
use POSIX ();

my $KA = 1103515245;
my $KC = 12345;

sub kernel {
  my ($n, $s) = @_;
  $s &= 0xFFFFFFFF;
  my $a = 0;
  for (my $i = 0; $i < $n; $i++) {
    $s = ($s * $KA + $KC) & 0xFFFFFFFF;
    $a = ($a + ($s >> 11)) & 0xFFFFFFFF;
  }
  return ($s, $a, sprintf("%08x", ($s ^ $a) & 0xFFFFFFFF));
}
sub uptime_ms {
  open(my $f, "<", "/proc/uptime") or return 0;
  my $l = <$f>; close($f);
  my ($s) = split(/\s+/, $l);
  return int($s * 1000);
}
sub stat_cpu {
  open(my $f, "<", "/proc/stat") or return (0,0,0,0);
  my $l = <$f>; close($f);
  my @p = split(/\s+/, $l);
  return ($p[1]+0, $p[3]+0, $p[4]+0, $p[8]+0);   # user, system, idle, steal
}
sub cpu_ticks {
  open(my $f, "<", "/proc/self/stat") or return 0;
  local $/; my $t = <$f>; close($f);
  my $i = rindex($t, ")");
  my @f = split(/\s+/, substr($t, $i + 2));
  return ($f[11] // 0) + ($f[12] // 0);
}

my $mode = shift @ARGV;
my $arch = (POSIX::uname())[4];

if ($mode eq "kernel") {
  my $n = shift @ARGV;
  my $seed = shift @ARGV;
  my $reps = shift @ARGV;
  $seed = oct($seed) if $seed =~ /^0x/i;
  $n += 0; $seed += 0; $reps += 0;
  my @runs;
  for (1 .. $reps) {
    my $c0 = cpu_ticks();
    my $w0 = uptime_ms();
    my ($s, $a, $d) = kernel($n, $seed);
    my $w1 = uptime_ms();
    my $c1 = cpu_ticks();
    push @runs, sprintf('{"digest":"%s","iters":%d,"cpu_ms":%d,"wall_ms":%d}',
                        $d, $n, ($c1 - $c0) * 10, ($w1 - $w0));
  }
  printf '{"impl":"perl","arch":"%s","runs":[%s]}' . "\n", $arch, join(",", @runs);
}
elsif ($mode eq "busy") {
  my $want = shift @ARGV;
  $want += 0;
  my $c0 = cpu_ticks();
  my $w0 = uptime_ms();
  my ($u0,$sy0,$id0,$st0) = stat_cpu();
  my $s = 0x1234;
  my $n = 0;
  while ((uptime_ms() - $w0) < $want * 1000) {
    my ($s2, $a2, $d2) = kernel(20000, $s);
    $s = $s2;
    $n += 20000;
  }
  my $c1 = cpu_ticks();
  my ($u1,$sy1,$id1,$st1) = stat_cpu();
  my $w1 = uptime_ms();
  printf '{"impl":"perl","secs":%.2f,"iters":%d,"cpu_ms":%d,"wall_ms":%d,"d_user":%d,"d_system":%d,"d_idle":%d,"d_steal":%d,"d_total":%d}' . "\n",
         $want, $n, ($c1 - $c0) * 10, ($w1 - $w0),
         $u1-$u0, $sy1-$sy0, $id1-$id0, $st1-$st0,
         ($u1-$u0)+($sy1-$sy0)+($id1-$id0)+($st1-$st0);
}
else { die "unknown mode $mode\n" }

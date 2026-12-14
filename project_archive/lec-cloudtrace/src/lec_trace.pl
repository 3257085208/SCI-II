#!/usr/bin/perl
# LEC-CloudTrace collector - perl-lite fallback for nodes without python3.
# Same record schema and identical integer kernel; clocks come from /proc/uptime
# and /proc/self/stat jiffies, so timing resolution is 10 ms and declared in meta.
use strict;
use warnings;
use POSIX ();

my $SCHEMA = "lec-cloudtrace/1";
my $KERNEL = "lcg32-v1";
my $KA = 1103515245;
my $KC = 12345;

my %A = (
  node => "unknown", outdir => "/tmp/lec-cloudtrace", duration => 600,
  interval_ms => 100, probe_min => 45, probe_max => 75, target_probe_ms => 600,
  seed => 0, iters => 0, fsync_every => 10,
);
my @argv = @ARGV;
while (@ARGV) {
  my $k = shift @ARGV;
  my $v = shift @ARGV;
  if    ($k eq "--node")        { $A{node} = $v }
  elsif ($k eq "--outdir")      { $A{outdir} = $v }
  elsif ($k eq "--duration")    { $A{duration} = $v + 0 }
  elsif ($k eq "--interval-ms") { $A{interval_ms} = $v + 0 }
  elsif ($k eq "--probe-min")   { $A{probe_min} = $v + 0 }
  elsif ($k eq "--probe-max")   { $A{probe_max} = $v + 0 }
  elsif ($k eq "--probe-ms")    { $A{target_probe_ms} = $v + 0 }
  elsif ($k eq "--seed")        { $A{seed} = $v + 0 }
  elsif ($k eq "--iters")       { $A{iters} = $v + 0 }
  else { print STDERR "unknown arg $k\n"; exit 2 }
}
mkdir $A{outdir} unless -d $A{outdir};
my $path = $A{outdir} . "/trace.jsonl";

sub jstr {
  my ($s) = @_;
  $s = "" unless defined $s;
  $s =~ s/([\\"])/\\$1/g;
  $s =~ s/\n/\\n/g;
  $s =~ s/\t/\\t/g;
  return '"' . $s . '"';
}
sub jenc {
  my ($v) = @_;
  return "null" unless defined $v;
  if (ref $v eq "HASH") {
    return "{" . join(",", map { jstr($_) . ":" . jenc($v->{$_}) } sort keys %$v) . "}";
  }
  if (ref $v eq "ARRAY") { return "[" . join(",", map { jenc($_) } @$v) . "]" }
  if ($v =~ /^-?\d+$/) { return $v }
  if ($v =~ /^-?\d*\.\d+([eE][-+]?\d+)?$/) { return $v }
  return jstr($v);
}

sub rd {
  my ($p) = @_;
  open(my $fh, "<", $p) or return undef;
  local $/;
  my $t = <$fh>;
  close($fh);
  return $t;
}
sub uptime_ms {
  my $t = rd("/proc/uptime");
  return undef unless defined $t;
  my ($s) = split(/\s+/, $t);
  return int($s * 1000);
}
sub proc_stat_cpu {
  my $t = rd("/proc/stat");
  return undef unless defined $t;
  for my $line (split(/\n/, $t)) {
    next unless $line =~ /^cpu\s/;
    my @f = split(/\s+/, $line);
    shift @f;
    my @names = qw(user nice system idle iowait irq softirq steal guest guest_nice);
    my %h;
    for my $i (0 .. 9) { $h{ $names[$i] } = ($f[$i] // 0) + 0 }
    return \%h;
  }
  return undef;
}
sub psi_cpu {
  my $t = rd("/proc/pressure/cpu");
  return undef unless defined $t;
  my %o;
  for my $line (split(/\n/, $t)) {
    next unless $line =~ /^(some|full)\s+(.*)$/;
    my $kind = $1;
    my $rest = $2;
    for my $kv (split(/\s+/, $rest)) {
      next unless $kv =~ /^([a-z0-9]+)=(.*)$/;
      $o{ $kind . "_" . $1 } = $2 + 0;
    }
  }
  return (%o ? \%o : undef);
}
sub self_stats {
  my $t = rd("/proc/self/stat");
  return {} unless defined $t;
  my $i = rindex($t, ")");
  my @f = split(/\s+/, substr($t, $i + 2));
  my %o = (utime_ticks => ($f[11] // 0) + 0, stime_ticks => ($f[12] // 0) + 0);
  my $st = rd("/proc/self/status") // "";
  $o{rss_kb} = $1 + 0 if $st =~ /^VmRSS:\s+(\d+)/m;
  my $io = rd("/proc/self/io") // "";
  $o{rchar} = $1 + 0 if $io =~ /^rchar:\s+(\d+)/m;
  $o{wchar} = $1 + 0 if $io =~ /^wchar:\s+(\d+)/m;
  $o{read_bytes} = $1 + 0 if $io =~ /^read_bytes:\s+(\d+)/m;
  $o{write_bytes} = $1 + 0 if $io =~ /^write_bytes:\s+(\d+)/m;
  return \%o;
}
sub cgroup_info {
  my %o = (version => undef, quota_cores => undef, usage_usec => undef,
           nr_throttled => undef, throttled_usec => undef);
  my $cg = rd("/proc/self/cgroup") // "";
  if ($cg =~ /0::(\S*)/) {
    my $rel = $1 || "/";
    $o{version} = "v2";
    $o{path} = $rel;
    for my $base ("/sys/fs/cgroup" . ($rel eq "/" ? "" : $rel), "/sys/fs/cgroup") {
      my $q = rd($base . "/cpu.max");
      if (defined $q && $q =~ /\S/) {
        chomp $q;
        my @p = split(/\s+/, $q);
        if ($p[0] eq "max") { $o{quota_cores} = undef }
        elsif (@p == 2 && $p[1] > 0) { $o{quota_cores} = sprintf("%.3f", $p[0] / $p[1]) }
        $o{quota_raw} = $q;
        last;
      }
      my $st = rd($base . "/cpu.stat");
      if (defined $st && $st =~ /usage_usec\s+(\d+)/) {
        $o{usage_usec} = $1 + 0;
        $o{nr_throttled} = $1 + 0 if $st =~ /nr_throttled\s+(\d+)/;
        $o{throttled_usec} = $1 + 0 if $st =~ /throttled_usec\s+(\d+)/;
        last;
      }
    }
  } else {
    $o{version} = "v1";
    my $q = rd("/sys/fs/cgroup/cpu/cpu.cfs_quota_us");
    my $p = rd("/sys/fs/cgroup/cpu/cpu.cfs_period_us");
    if (defined $q && defined $p) {
      chomp($q);
      chomp($p);
      $o{quota_raw} = $q . " " . $p;
      $o{quota_cores} = ($q < 0 || $p <= 0) ? undef : sprintf("%.3f", $q / $p);
    }
  }
  return \%o;
}

# identical integer kernel: 32-bit LCG, exact inside 64-bit integers
sub kernel {
  my ($n, $s) = @_;
  $s &= 0xFFFFFFFF;
  my $acc = 0;
  for (my $i = 0; $i < $n; $i++) {
    $s = ($s * $KA + $KC) & 0xFFFFFFFF;
    $acc = ($acc + ($s >> 11)) & 0xFFFFFFFF;
  }
  return ($s, $acc, sprintf("%08x", ($s ^ $acc) & 0xFFFFFFFF));
}

my $fd;
open($fd, ">>", $path) or die "cannot open $path: $!";
binmode($fd);
my $wcount = 0;
my $wbytes = 0;
my @werr;
sub writerec {
  my ($rec) = @_;
  my $line = jenc($rec) . "\n";
  my $ok = syswrite($fd, $line);
  if (!$ok) { push @werr, "$!"; return 0 }
  $wcount++;
  $wbytes += length($line);
  if ($A{fsync_every} > 0 && $wcount % $A{fsync_every} == 0) {
    eval { POSIX::fsync(fileno($fd)) };
  }
  return 1;
}

my $seed = $A{seed} || (int(rand(1 << 30)) ^ ($$ << 8) ^ time());
srand($seed);
my $ncpu = 0;
{
  my $t = rd("/proc/stat") // "";
  while ($t =~ /^cpu\d+\s/gm) { $ncpu++ }
}
$ncpu = 1 unless $ncpu;
my ($sys, $nodename, $release, $version, $machine) = POSIX::uname();
my $host = $nodename // "";
my $arch = $machine // "";
my $kern = $release // "";

my $cal_n = 50000;
my $cal_dt = 0;
for (1 .. 6) {
  my $cs0 = uptime_ms();
  kernel($cal_n, 0x12345678);
  my $cs1 = uptime_ms();
  $cal_dt = $cs1 - $cs0;
  last if $cal_dt >= 100;
  $cal_n *= 2;
}
$cal_dt = 100 if $cal_dt < 1;
my $rate = $cal_n / ($cal_dt / 1000.0);
my $iters = $A{iters} || int($rate * ($A{target_probe_ms} / 1000.0));
$iters = 100_000 if $iters < 100_000;
$iters = 20_000_000 if $iters > 20_000_000;

my %meta = (
  type => "meta", schema => $SCHEMA, node => $A{node}, host => $host,
  arch => $arch, kernel => $kern, ncpu => $ncpu,
  impl => "perl-lite-" . $],
  clock_source => "proc_uptime_10ms+jiffies_10ms",
  precision_ns => 10_000_000,
  passive_interval_ms => $A{interval_ms},
  probe => { kernel => $KERNEL, iters => $iters,
             interval_s => [ $A{probe_min}, $A{probe_max} ],
             target_probe_ms => $A{target_probe_ms},
             calib_iters_per_s => int($rate) },
  seed => $seed, duration_s => $A{duration},
  cgroup => cgroup_info(),
  t_start_mono_ms => uptime_ms(), t_start_real_s => time(),
  argv => \@argv,
);
writerec(\%meta);

my $t0 = uptime_ms();
my $deadline = $t0 + int($A{duration} * 1000);
my $interval_ms = $A{interval_ms};
my $next_tick = $t0 + int($interval_ms);
my $next_probe = $t0 + int(($A{probe_min} + rand($A{probe_max} - $A{probe_min})) * 1000);
my $prev = proc_stat_cpu();
my $prev_ts = $t0;
my $prev_cg;
my $seq = 0;
my $probes = 0;
my $probe_cpu_ms = 0;
my $probe_wall_ms = 0;
my $state = 0xC0FFEE01;
my $stop = 0;
$SIG{TERM} = sub { $stop = 1 };
$SIG{INT}  = sub { $stop = 1 };

while (!$stop) {
  my $now = uptime_ms();
  last if $now >= $deadline;
  if ($now < $next_tick) {
    my $d = ($next_tick - $now) / 1000.0;
    $d = 0.05 if $d > 0.05;
    select(undef, undef, undef, $d);
    next;
  }
  my $st = proc_stat_cpu();
  my %d;
  if (defined $prev && defined $st) {
    for my $k (keys %$st) { $d{$k} = $st->{$k} - ($prev->{$k} // 0) }
  }
  my $cg = ($seq % 10 == 0) ? cgroup_info() : undef;
  my $rec = {
    type => "passive", seq => $seq, t_mono_ms => $now, t_real_s => time(),
    dt_ms => ($now - $prev_ts),
    stat => $st, d_stat => (defined $st ? \%d : undef),
    psi => psi_cpu(), self => self_stats(),
  };
  if (defined $cg) {
    my %c = %$cg;
    $c{usage_delta_usec} = (defined $c{usage_usec} && defined $prev_cg)
      ? $c{usage_usec} - $prev_cg : undef;
    $prev_cg = $c{usage_usec} if defined $c{usage_usec};
    $rec->{cgroup} = \%c;
  }
  writerec($rec);
  $seq++;
  $prev = $st;
  $prev_ts = $now;
  $next_tick += int($interval_ms);
  if ($next_tick < $now) {
    writerec({ type => "note", t_real_s => time(), level => "warn",
               msg => "cadence_resync", lateness_ms => $now - $next_tick });
    $next_tick = $now + int($interval_ms);
  }
  if (uptime_ms() >= $next_probe && !$stop) {
    my $p0 = uptime_ms();
    my $c0 = self_stats();
    my $seed_state = ($state + $seq) & 0xFFFFFFFF;
    my ($so, $ac, $dg) = kernel($iters, $seed_state);
    my $c1 = self_stats();
    my $p1 = uptime_ms();
    $state = ($state * 1664525 + 1013904223) & 0xFFFFFFFF;
    my $cpu_ms = (($c1->{utime_ticks} - $c0->{utime_ticks})
                + ($c1->{stime_ticks} - $c0->{stime_ticks})) * 10;
    $probe_cpu_ms += $cpu_ms;
    $probe_wall_ms += ($p1 - $p0);
    $probes++;
    writerec({
      type => "probe", seq => $seq, t_start_mono_ms => $p0, t_end_mono_ms => $p1,
      t_start_real_s => time(), iters => $iters, digest => $dg,
      state_in => sprintf("%08x", $seed_state), wall_ms => ($p1 - $p0),
      cpu_ms => $cpu_ms, precision_ns => 10_000_000,
      ns_per_iter => $iters ? ($cpu_ms * 1_000_000 / $iters) : undef,
      units_per_cpu_s => $cpu_ms ? int($iters / ($cpu_ms / 1000.0)) : undef,
      cpu_share_of_wall => ($p1 - $p0) ? sprintf("%.4f", $cpu_ms / ($p1 - $p0)) : undef,
    });
    $next_probe = uptime_ms() + int(($A{probe_min} + rand($A{probe_max} - $A{probe_min})) * 1000);
  }
}
my $elapsed = uptime_ms() - $t0;
writerec({
  type => "stop", node => $A{node}, samples => $seq, probes => $probes,
  elapsed_ms => $elapsed, t_end_mono_ms => uptime_ms(), t_end_real_s => time(),
  probe_cpu_ms => $probe_cpu_ms, probe_wall_ms => $probe_wall_ms,
  cpu_duty => $elapsed ? sprintf("%.6f", $probe_cpu_ms / $elapsed) : undef,
  bytes_written => $wbytes, write_errors => \@werr,
  final_state => sprintf("%08x", $state),
});
close($fd);
printf "{\"node\":\"%s\",\"samples\":%d,\"probes\":%d,\"elapsed_s\":%.1f,\"out\":\"%s\",\"bytes\":%d}\n",
  $A{node}, $seq, $probes, $elapsed / 1000.0, $path, $wbytes;

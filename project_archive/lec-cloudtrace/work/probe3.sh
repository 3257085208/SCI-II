echo "perl=$(command -v perl || echo MISSING)"
perl -e 'use Time::HiRes qw(clock_gettime CLOCK_MONOTONIC CLOCK_THREAD_CPUTIME_ID); my $t=clock_gettime(CLOCK_THREAD_CPUTIME_ID); print "perl_version=$]\nhr_ok=1\nthread=$t\n"' 2>&1 | head -4
echo "awk=$(command -v awk) mawk=$(command -v mawk) gawk=$(command -v gawk)"
echo "nc=$(command -v nc) timeout=$(command -v timeout)"
# nginx-test.sh - ROOT: nginx -t on the configuration nginx would load. Changes nothing.
qf_out=$(/usr/sbin/nginx -t 2>&1); qf_rc=$?
printf '%s\n' "$qf_out"
echo "NGINX-T-RC=$qf_rc"
exit $qf_rc

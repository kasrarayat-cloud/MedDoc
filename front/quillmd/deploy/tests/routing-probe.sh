# routing-probe.sh <probes.txt> - TEST ONLY, run inside a throwaway curl container that shares the
# throwaway nginx container's network namespace (--network container:<it>; that nginx has no other
# network). One line per probe (input: <socket> <name> <address> <port> tls|plain <path>):
#   PROBE <socket> <name>[<path> unless it is /] | cn=<the certificate's CN, or -> status=<code> loc=<Location, or -> body=<sha256>
# The certificate tells which server block's TLS settings answered (every certificate path of the
# configuration has its own dummy, its CN naming the path); status, Location and body tell the rest.
while read -r sock name addr port kind path; do
  [ -n "$sock" ] || continue
  path="${path:-/}"; label="$name"; [ "$path" = / ] || label="$name$path"
  if [ "$kind" = tls ]; then url="https://$name:$port$path"; else url="http://$name:$port$path"; fi
  rm -f /tmp/b /tmp/h /tmp/e
  curl -sk -m 8 -v --resolve "$name:$port:$addr" -o /tmp/b -D /tmp/h "$url" 2>/tmp/e
  status=$(sed -n '1s/^HTTP\/[0-9.]* \([0-9]*\).*/\1/p' /tmp/h 2>/dev/null)
  cn=$(sed -n 's/^\*  *subject: .*CN *= *\([^,;/]*\).*/\1/p' /tmp/e | head -n 1 | tr -d ' \r')
  loc=$(sed -n 's/^[Ll]ocation: *//p' /tmp/h 2>/dev/null | tr -d '\r' | head -n 1)
  if [ -f /tmp/b ]; then body=$(sha256sum < /tmp/b | cut -d' ' -f1); else body=none; fi
  echo "PROBE $sock $label | cn=${cn:--} status=${status:--} loc=${loc:--} body=$body"
done < "$1"

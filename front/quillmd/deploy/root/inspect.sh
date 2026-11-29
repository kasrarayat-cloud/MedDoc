# inspect.sh - READ-ONLY facts for PRE and POST. Run as the invoking user in production
# (every path here is world-readable); writes nothing. The only contents read are the
# quillmd vhost's and quillfront's, for their sha256.
V=/etc/nginx/sites-available/quillmd
L=/etc/nginx/sites-enabled/quillmd
QF=/etc/nginx/sites-available/quillfront
QL=/etc/nginx/sites-enabled/quillfront
W=/var/www/quillmd-front
if [ -f "$V" ] && [ ! -L "$V" ]; then echo "VHOST $(stat -c '%a %u %g %s' "$V") $(qf_sha "$V")"; else echo "VHOST not-a-regular-file"; fi
echo "ENABLED $(readlink "$L" 2>/dev/null || echo none)"
if [ -L "$QF" ]; then echo "QF-FILE symlink"
elif [ -f "$QF" ]; then echo "QF-FILE present $(stat -c '%a %u %g %s' "$QF") $(qf_sha "$QF")"
elif [ -e "$QF" ]; then echo "QF-FILE not-a-regular-file"
else echo "QF-FILE absent"; fi
if [ -L "$QL" ]; then echo "QF-LINK $(readlink "$QL")"
elif [ -e "$QL" ]; then echo "QF-LINK not-a-symlink"
else echo "QF-LINK absent"; fi
if [ -L "$W" ]; then echo "WEB symlink"
elif [ -d "$W" ]; then
  echo "WEB present"
  echo "WEB-CURRENT $(readlink "$W/current" 2>/dev/null || echo none)"
  for e in "$W"/* "$W"/.[!.]*; do
    [ -e "$e" ] || [ -L "$e" ] || continue
    n=${e##*/}
    if [ -L "$e" ]; then t=L; elif [ -d "$e" ]; then t=D; elif [ -f "$e" ]; then t=F; else t=X; fi
    echo "WEB-TOP $t $n"
  done
  if [ -d "$W/releases" ] && [ ! -L "$W/releases" ]; then
    for e in "$W/releases"/* "$W/releases"/.[!.]*; do
      [ -e "$e" ] || [ -L "$e" ] || continue
      if [ -L "$e" ]; then t=L; elif [ -d "$e" ]; then t=D; elif [ -f "$e" ]; then t=F; else t=X; fi
      echo "WEB-RELEASE $t ${e##*/}"
    done
  fi
elif [ -e "$W" ]; then echo "WEB not-a-directory"
else echo "WEB absent"; fi
echo "INSPECT-DONE"

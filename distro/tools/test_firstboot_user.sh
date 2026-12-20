#!/bin/sh
# Root-only hermetic tests for the first-boot account state machine.
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Run this test as root (Alpine CI container)." >&2; exit 2; }
SCRIPT="${SCRIPT:-distro/tools/rattle-firstboot-console.sh}"
SCRIPT="$(CDPATH= cd -- "$(dirname -- "$SCRIPT")" && pwd)/$(basename -- "$SCRIPT")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
MOCK="$TMP/mock-bin"
mkdir -p "$MOCK"

cat > "$MOCK/adduser" <<'MOCK'
#!/bin/sh
set -eu
while [ "$#" -gt 0 ]; do
  case "$1" in
    -D) shift ;;
    -h|-s) shift 2 ;;
    *) name="$1"; shift ;;
  esac
done
root="$RATTLE_FIRSTBOOT_TEST_ROOT"
printf '%s:x:1000:1000::/home/%s:/bin/ash\n' "$name" "$name" >> "$root/etc/passwd"
printf '%s:!:20600:0:99999:7:::\n' "$name" >> "$root/etc/shadow"
MOCK
cat > "$MOCK/passwd" <<'MOCK'
#!/bin/sh
set -eu
name="$1"
if [ -e "$RATTLE_FIRSTBOOT_TEST_ROOT/fail-passwd-once" ]; then
  rm -f "$RATTLE_FIRSTBOOT_TEST_ROOT/fail-passwd-once"
  exit 1
fi
IFS= read -r first || exit 1
IFS= read -r second || exit 1
[ "$first" = "$second" ] || exit 1
tmp="$RATTLE_FIRSTBOOT_TEST_ROOT/etc/shadow.tmp"
awk -F: -v name="$name" -v hash='$6$test-only-hash' 'BEGIN { OFS=":" } $1 == name { $2=hash } { print }' "$RATTLE_FIRSTBOOT_TEST_ROOT/etc/shadow" > "$tmp"
mv "$tmp" "$RATTLE_FIRSTBOOT_TEST_ROOT/etc/shadow"
MOCK
cat > "$MOCK/addgroup" <<'MOCK'
#!/bin/sh
set -eu
root="$RATTLE_FIRSTBOOT_TEST_ROOT"
if [ "$1" = "-S" ]; then
  grep -q '^wheel:' "$root/etc/group" || printf '%s\n' 'wheel:x:10:' >> "$root/etc/group"
  exit 0
fi
name="$1"
group="$2"
tmp="$root/etc/group.tmp"
awk -F: -v group="$group" -v name="$name" '
  BEGIN { OFS=":" }
  $1 == group {
    if ($4 == "") $4=name
    else if (("," $4 ",") !~ ("," name ",")) $4=$4 "," name
  }
  { print }
' "$root/etc/group" > "$tmp"
mv "$tmp" "$root/etc/group"
MOCK
cat > "$MOCK/doas" <<'MOCK'
#!/bin/sh
set -eu
[ "$1" = "-C" ]
awk 'NR == 1 && $0 == "permit :wheel as root" { ok=1 }
     END { exit !(NR == 1 && ok) }' "$2"
MOCK
cat > "$MOCK/getty" <<'MOCK'
#!/bin/sh
printf '%s\n' RONIN_GETTY_EXECUTED
MOCK
chmod 0755 "$MOCK/"*

new_root() {
  root="$1"
  mkdir -p "$root/etc" "$root/var/lib"
  printf '%s\n' 'root:x:0:0:root:/root:/bin/ash' > "$root/etc/passwd"
  printf '%s\n' 'root:!:20600:0:99999:7:::' > "$root/etc/shadow"
  printf '%s\n' 'root:x:0:' 'wheel:x:10:root' > "$root/etc/group"
}

run_firstboot() {
  root="$1"
  input="$2"
  log="$3"
  printf '%b' "$input" | env \
    RATTLE_FIRSTBOOT_TEST_ROOT="$root" \
    RATTLE_FIRSTBOOT_TEST_PATH="$MOCK" \
    RATTLE_GETTY_BIN="$MOCK/getty" \
    sh "$SCRIPT" > "$log" 2>&1
}

ROOT1="$TMP/fresh"
new_root "$ROOT1"
run_firstboot "$ROOT1" 'Root\nronintest\ncorrect-horse\ncorrect-horse\n' "$TMP/fresh.log"
grep -q 'Invalid username' "$TMP/fresh.log"
grep -q 'RATTLE_FIRSTBOOT_COMPLETE' "$TMP/fresh.log"
grep -q 'RONIN_GETTY_EXECUTED' "$TMP/fresh.log"
! grep -q 'correct-horse' "$TMP/fresh.log"
grep -qx 'schema=1' "$ROOT1/var/lib/rattle-ronin/firstboot-v1"
grep -qx 'username=ronintest' "$ROOT1/var/lib/rattle-ronin/firstboot-v1"
grep -qx 'permit :wheel as root' "$ROOT1/etc/doas.conf"
[ "$(stat -c '%a' "$ROOT1/etc/doas.conf")" = 400 ]
[ "$(stat -c '%a' "$ROOT1/var/lib/rattle-ronin/firstboot-v1")" = 600 ]
grep -q '^root:!:' "$ROOT1/etc/shadow"
grep -q '^ronintest:\$6\$test-only-hash:' "$ROOT1/etc/shadow"
grep -q '^wheel:x:10:root,ronintest$' "$ROOT1/etc/group"

# A valid marker must bypass the wizard on subsequent boots.
run_firstboot "$ROOT1" '' "$TMP/reboot.log"
! grep -q 'RATTLE_FIRSTBOOT_USERNAME' "$TMP/reboot.log"
grep -q 'RONIN_GETTY_EXECUTED' "$TMP/reboot.log"

# A password interruption leaves the account locked and no completion marker;
# a second boot resumes without duplicating the account.
ROOT2="$TMP/interrupted"
new_root "$ROOT2"
: > "$ROOT2/fail-passwd-once"
if run_firstboot "$ROOT2" 'resumeuser\nunused\nunused\n' "$TMP/interrupted.log"; then
  echo "expected simulated passwd interruption to fail" >&2
  exit 1
fi
grep -q '^resumeuser:!:' "$ROOT2/etc/shadow"
[ ! -e "$ROOT2/var/lib/rattle-ronin/firstboot-v1" ]
run_firstboot "$ROOT2" 'resumeuser\nresume-pass\nresume-pass\n' "$TMP/resume.log"
[ "$(grep -c '^resumeuser:' "$ROOT2/etc/passwd")" -eq 1 ]
grep -q '^resumeuser:\$6\$test-only-hash:' "$ROOT2/etc/shadow"
grep -q 'RATTLE_FIRSTBOOT_COMPLETE' "$TMP/resume.log"
! grep -q 'resume-pass' "$TMP/resume.log"

# A malformed marker enters safe repair; it never silently reaches getty
# without completing the account invariants again.
printf '%s\n' 'tampered' > "$ROOT1/var/lib/rattle-ronin/firstboot-v1"
if run_firstboot "$ROOT1" '' "$TMP/tamper.log"; then
  echo "expected malformed marker repair to require console input" >&2
  exit 1
fi
grep -q 'RATTLE_FIRSTBOOT_MARKER_INVALID' "$TMP/tamper.log"
! grep -q 'RONIN_GETTY_EXECUTED' "$TMP/tamper.log"
grep -q '^root:!:' "$ROOT1/etc/shadow"

# An unlocked root hash must fail closed before any user prompt.
ROOT6="$TMP/unlocked-root"
new_root "$ROOT6"
sed 's/^root:!:/root:$6$not-locked:/' "$ROOT6/etc/shadow" > "$TMP/unlocked.shadow"
mv "$TMP/unlocked.shadow" "$ROOT6/etc/shadow"
if run_firstboot "$ROOT6" '' "$TMP/unlocked-root.log"; then
  echo "expected an unlocked root account to be rejected" >&2
  exit 1
fi
grep -q 'root account is ambiguous or not locked' "$TMP/unlocked-root.log"
[ ! -e "$ROOT6/var/lib/rattle-ronin/firstboot-v1" ]

# Duplicate root shadow entries must fail closed even when the first is locked.
ROOT4="$TMP/duplicate-root-shadow"
new_root "$ROOT4"
printf '%s\n' 'root:!:20600:0:99999:7:::' >> "$ROOT4/etc/shadow"
if run_firstboot "$ROOT4" '' "$TMP/duplicate-root.log"; then
  echo "expected duplicate root shadow entries to be rejected" >&2
  exit 1
fi
grep -q 'root account is ambiguous or not locked' "$TMP/duplicate-root.log"
[ ! -e "$ROOT4/var/lib/rattle-ronin/firstboot-v1" ]

# Duplicate local account records must not be reused or validated as unique.
ROOT5="$TMP/duplicate-user-records"
new_root "$ROOT5"
printf '%s\n' 'dupeuser:x:1000:1000::/home/dupeuser:/bin/ash' 'dupeuser:x:1001:1001::/home/dupeuser:/bin/ash' >> "$ROOT5/etc/passwd"
printf '%s\n' 'dupeuser:$6$existing:20600:0:99999:7:::' >> "$ROOT5/etc/shadow"
if run_firstboot "$ROOT5" 'dupeuser\ndupeuser\ndupeuser\n' "$TMP/duplicate-user.log"; then
  echo "expected duplicate passwd records to be rejected" >&2
  exit 1
fi
grep -q 'ambiguous passwd/shadow records' "$TMP/duplicate-user.log"
[ ! -e "$ROOT5/var/lib/rattle-ronin/firstboot-v1" ]

# Duplicate root passwd records must fail closed even with UID 0.
ROOT7="$TMP/duplicate-root-passwd"
new_root "$ROOT7"
printf '%s\n' 'root:x:0:0:root:/root:/bin/ash' >> "$ROOT7/etc/passwd"
if run_firstboot "$ROOT7" '' "$TMP/duplicate-root-passwd.log"; then
  echo "expected duplicate root passwd records to be rejected" >&2
  exit 1
fi
grep -q 'root account is ambiguous or not locked' "$TMP/duplicate-root-passwd.log"
[ ! -e "$ROOT7/var/lib/rattle-ronin/firstboot-v1" ]

# A second UID-0 account is a root-equivalent login even if root itself is locked.
ROOT9="$TMP/duplicate-uid-zero"
new_root "$ROOT9"
printf '%s\n' 'toor:x:0:0:root:/root:/bin/ash' >> "$ROOT9/etc/passwd"
if run_firstboot "$ROOT9" '' "$TMP/duplicate-uid-zero.log"; then
  echo "expected a second UID-0 account to be rejected" >&2
  exit 1
fi
grep -q 'root account is ambiguous or not locked' "$TMP/duplicate-uid-zero.log"
[ ! -e "$ROOT9/var/lib/rattle-ronin/firstboot-v1" ]

# Duplicate wheel groups make doas group authorization ambiguous.
ROOT8="$TMP/duplicate-wheel-group"
new_root "$ROOT8"
printf '%s\n' 'wheel:x:11:other' >> "$ROOT8/etc/group"
if run_firstboot "$ROOT8" '' "$TMP/duplicate-wheel.log"; then
  echo "expected duplicate wheel group records to be rejected" >&2
  exit 1
fi
grep -q 'wheel group records are ambiguous' "$TMP/duplicate-wheel.log"
[ ! -e "$ROOT8/var/lib/rattle-ronin/firstboot-v1" ]

# A pre-existing policy must be exactly the single intended rule.
# An extra directive must stop setup before the completion marker is written.
ROOT3="$TMP/extra-doas-policy"
new_root "$ROOT3"
printf '%s\n' 'permit :wheel as root' 'permit root as root' > "$ROOT3/etc/doas.conf"
chmod 0400 "$ROOT3/etc/doas.conf"
if run_firstboot "$ROOT3" 'policyuser\npolicy-pass\npolicy-pass\n' "$TMP/extra-policy.log"; then
  echo "expected an extra doas directive to be rejected" >&2
  exit 1
fi
grep -q 'unexpected doas policy' "$TMP/extra-policy.log"
[ ! -e "$ROOT3/var/lib/rattle-ronin/firstboot-v1" ]

# Wheel must not alias GID 0 or another group name's GID.
ROOT10="$TMP/wheel-gid-zero"
new_root "$ROOT10"
sed 's/^wheel:x:10:/wheel:x:0:/' "$ROOT10/etc/group" > "$TMP/wheel-zero.group"
mv "$TMP/wheel-zero.group" "$ROOT10/etc/group"
if run_firstboot "$ROOT10" '' "$TMP/wheel-zero.log"; then
  echo "expected wheel GID 0 to be rejected" >&2
  exit 1
fi
grep -q 'wheel group records are ambiguous' "$TMP/wheel-zero.log"
[ ! -e "$ROOT10/var/lib/rattle-ronin/firstboot-v1" ]

ROOT11="$TMP/wheel-gid-alias"
new_root "$ROOT11"
printf '%s\n' 'staff:x:010:other' >> "$ROOT11/etc/group"
if run_firstboot "$ROOT11" '' "$TMP/wheel-alias.log"; then
  echo "expected a duplicate wheel GID to be rejected" >&2
  exit 1
fi
grep -q 'wheel group records are ambiguous' "$TMP/wheel-alias.log"
[ ! -e "$ROOT11/var/lib/rattle-ronin/firstboot-v1" ]

ROOT12="$TMP/wheel-gid-overflow"
new_root "$ROOT12"
sed 's/^wheel:x:10:/wheel:x:4294967296:/' "$ROOT12/etc/group" > "$TMP/wheel-overflow.group"
mv "$TMP/wheel-overflow.group" "$ROOT12/etc/group"
if run_firstboot "$ROOT12" '' "$TMP/wheel-overflow.log"; then
  echo "expected an out-of-range wheel GID to be rejected" >&2
  exit 1
fi
grep -q 'wheel group records are ambiguous' "$TMP/wheel-overflow.log"
[ ! -e "$ROOT12/var/lib/rattle-ronin/firstboot-v1" ]

echo "RATTLE_C2_FIRSTBOOT_TESTS_OK"

#!/bin/sh
# Rattle Ronin C2: secure first-boot account provisioning on the local console.
set -eu

ROOT="${RATTLE_FIRSTBOOT_TEST_ROOT:-}"
if [ -n "$ROOT" ]; then
  PATH="${RATTLE_FIRSTBOOT_TEST_PATH:-}:$PATH"
fi
PATH="$PATH:/usr/sbin:/usr/bin:/sbin:/bin"
export PATH
umask 077

GETTY_BIN="${RATTLE_GETTY_BIN:-/sbin/getty}"
root_path() {
  printf '%s%s' "$ROOT" "$1"
}

PASSWD_FILE="$(root_path /etc/passwd)"
SHADOW_FILE="$(root_path /etc/shadow)"
GROUP_FILE="$(root_path /etc/group)"
DOAS_FILE="$(root_path /etc/doas.conf)"
DOAS_DIR="$(root_path /etc/doas.d)"
STATE_DIR="$(root_path /var/lib/rattle-ronin)"
MARKER="$STATE_DIR/firstboot-v1"

fail() {
  printf '%s\n' "RATTLE_FIRSTBOOT_ERROR: $*" >&2
  exit 1
}

[ "$(id -u)" -eq 0 ] || fail "must run as root"
[ -f "$PASSWD_FILE" ] && [ -f "$SHADOW_FILE" ] && [ -f "$GROUP_FILE" ] || fail "account databases are missing"
if [ -z "$ROOT" ] && [ ! -t 0 ]; then
  fail "first-boot setup requires the local console"
fi

root_is_locked() {
  # Root identity must be unique in both account databases and UID 0.
  awk -F: '$1 == "root" { root_count++; root_uid=$3 }
    $3 == "0" { uid_zero_count++; uid_zero_name=$1 }
    END {
      exit !(root_count == 1 && root_uid == "0"
             && uid_zero_count == 1 && uid_zero_name == "root")
    }' "$PASSWD_FILE" || return 1
  # A duplicate root shadow entry is ambiguous even if the first hash is locked.
  awk -F: '$1 == "root" { count++; hash=$2 }
    END { exit !(count == 1 && hash ~ /^[!*]/) }' "$SHADOW_FILE"
}

wheel_group_is_unique_or_absent() {
  wheel_gid="$(awk -F: '$1 == "wheel" { count++; gid=$3 }
    END { if (count == 0) exit 0; if (count != 1 || gid !~ /^[1-9][0-9]*$/ || length(gid) > 10 || gid + 0 > 4294967295) exit 1; print gid }' "$GROUP_FILE")" || return 1
  [ -z "$wheel_gid" ] && return 0
  gid_count="$(awk -F: -v gid="$wheel_gid" '$3 ~ /^[0-9]+$/ && ($3 + 0) == (gid + 0) { count++ } END { print count+0 }' "$GROUP_FILE")"
  [ "$gid_count" = "1" ]
}

account_records_are_unique() {
  name="$1"
  passwd_count="$(awk -F: -v name="$name" '$1 == name { count++ } END { print count+0 }' "$PASSWD_FILE")"
  shadow_count="$(awk -F: -v name="$name" '$1 == name { count++ } END { print count+0 }' "$SHADOW_FILE")"
  [ "$passwd_count" = "1" ] && [ "$shadow_count" = "1" ]
}

user_hash() {
  awk -F: -v name="$1" '$1 == name { print $2; exit }' "$SHADOW_FILE"
}

user_exists() {
  awk -F: -v name="$1" '$1 == name { found=1 } END { exit !found }' "$PASSWD_FILE"
}

user_is_wheel() {
  awk -F: -v name="$1" '
    $1 == "wheel" {
      group_count++
      count = split($4, members, ",")
      for (i = 1; i <= count; i++) if (members[i] == name) found=1
    }
    END { exit !(group_count == 1 && found) }
  ' "$GROUP_FILE"
}

valid_username() {
  candidate="$1"
  case "$candidate" in
    ''|*[!a-z0-9_-]*|[!a-z_]* ) return 1 ;;
  esac
  [ "${#candidate}" -le 32 ] || return 1
  case "$candidate" in
    root|bin|daemon|adm|lp|sync|shutdown|halt|mail|news|uucp|operator|nobody|www-data|sshd|cron) return 1 ;;
  esac
  return 0
}

# Accept exactly the single intended rule. A matching line plus additional
# directives is not equivalent to the least-privilege first-boot policy.
doas_policy_is_exact() {
  [ -f "$DOAS_FILE" ] && [ ! -L "$DOAS_FILE" ] || return 1
  awk 'NR == 1 && $0 == "permit :wheel as root" { ok=1 }
       END { exit !(NR == 1 && ok) }' "$DOAS_FILE"
}

validate_account() {
  name="$1"
  user_exists "$name" || return 1
  account_records_are_unique "$name" || return 1
  account_record="$(awk -F: -v name="$name" '$1 == name { print $3 ":" $6 ":" $7; exit }' "$PASSWD_FILE")"
  uid="${account_record%%:*}"
  account_tail="${account_record#*:}"
  home="${account_tail%%:*}"
  shell_path="${account_tail#*:}"
  case "$uid" in ''|*[!0-9]*) return 1 ;; esac
  [ "$uid" -ge 1000 ] 2>/dev/null || return 1
  [ "$home" = "/home/$name" ] && [ "$shell_path" = "/bin/ash" ] || return 1
  hash="$(user_hash "$name")"
  case "$hash" in ''|'!'*|'*') return 1 ;; esac
  user_is_wheel "$name" || return 1
  root_is_locked || return 1
  [ ! -e "$DOAS_DIR" ] && [ ! -L "$DOAS_DIR" ] || return 1
  doas_policy_is_exact || return 1
  [ "$(stat -c '%u' "$DOAS_FILE")" = "0" ] || return 1
  [ "$(stat -c '%a' "$DOAS_FILE")" = "400" ] || return 1
  doas -C "$DOAS_FILE" >/dev/null 2>&1 || return 1
  return 0
}

root_is_locked || fail "root account is ambiguous or not locked; refusing first-boot setup"
wheel_group_is_unique_or_absent || fail "wheel group records are ambiguous; refusing first-boot setup"

if [ -e "$MARKER" ] || [ -L "$MARKER" ]; then
  [ -d "$STATE_DIR" ] && [ ! -L "$STATE_DIR" ] || fail "first-boot state directory is invalid"
  [ "$(stat -c '%u' "$STATE_DIR")" = "0" ] || fail "first-boot state directory is not root-owned"
  [ "$(stat -c '%a' "$STATE_DIR")" = "755" ] || fail "first-boot state directory permissions are not 0755"
  [ -f "$MARKER" ] && [ ! -L "$MARKER" ] || fail "first-boot marker is not a regular file"
  [ "$(stat -c '%u' "$MARKER")" = "0" ] || fail "first-boot marker is not root-owned"
  [ "$(stat -c '%a' "$MARKER")" = "600" ] || fail "first-boot marker permissions are not 0600"
  marker_schema="$(sed -n '1p' "$MARKER")"
  marker_user_line="$(sed -n '2p' "$MARKER")"
  marker_lines="$(wc -l < "$MARKER" | tr -d ' ')"
  if [ "$marker_schema" = "schema=1" ] && [ "$marker_lines" = "2" ]; then
    case "$marker_user_line" in
      username=*) marker_user="${marker_user_line#username=}" ;;
      *) marker_user="" ;;
    esac
    valid_username "$marker_user" || fail "first-boot marker contains an invalid username"
    validate_account "$marker_user" || fail "first-boot account invariants failed; use recovery media"
    exec "$GETTY_BIN" -L 115200 ttyS0 vt100
  fi
  printf '%s\n' "RATTLE_FIRSTBOOT_MARKER_INVALID: entering safe repair flow"
fi

[ ! -L "$STATE_DIR" ] || fail "first-boot state directory must not be a symlink"
[ ! -e "$STATE_DIR" ] || [ -d "$STATE_DIR" ] || fail "first-boot state path is not a directory"
mkdir -p "$STATE_DIR"
chown root:root "$STATE_DIR"
chmod 0755 "$STATE_DIR"
[ "$(stat -c '%u' "$STATE_DIR")" = "0" ] || fail "first-boot state directory is not root-owned"
[ "$(stat -c '%a' "$STATE_DIR")" = "755" ] || fail "first-boot state directory permissions are not 0755"

username=""
attempt=0
while [ "$attempt" -lt 3 ]; do
  attempt=$((attempt + 1))
  printf '%s' 'RATTLE_FIRSTBOOT_USERNAME: '
  IFS= read -r username || fail "console input ended before username was entered"
  if ! valid_username "$username"; then
    printf '%s\n' 'Invalid username. Use 1-32 lowercase letters, digits, underscore or hyphen; first character must be a letter or underscore.'
    continue
  fi
  if user_exists "$username"; then
    account_records_are_unique "$username" || {
      printf '%s\\n' 'Existing account has ambiguous passwd/shadow records.'
      continue
    }
    account_record="$(awk -F: -v name="$username" '$1 == name { print $3 ":" $6 ":" $7; exit }' "$PASSWD_FILE")"
    uid="${account_record%%:*}"
    account_tail="${account_record#*:}"
    home="${account_tail%%:*}"
    shell_path="${account_tail#*:}"
    case "$uid" in ''|*[!0-9]*) printf '%s\n' 'Existing account has invalid UID.'; continue ;; esac
    [ "$uid" -ge 1000 ] 2>/dev/null || { printf '%s\n' 'Refusing to reuse a system account.'; continue; }
    [ "$home" = "/home/$username" ] && [ "$shell_path" = "/bin/ash" ] || {
      printf '%s\n' 'Existing account does not match the first-boot account policy.'
      continue
    }
  fi
  break
done
[ -n "$username" ] && valid_username "$username" || fail "no valid username supplied"
if user_exists "$username"; then
  account_records_are_unique "$username" || fail "ambiguous passwd/shadow records for selected account"
fi

if ! user_exists "$username"; then
  adduser -D -h "/home/$username" -s /bin/ash "$username" || fail "could not create the local user"
fi

hash="$(user_hash "$username")"
case "$hash" in
  ''|'!'*|'*')
    printf '%s\n' 'Set a password for the new account. Password input is handled by passwd and is not echoed.'
    passwd "$username" || fail "password setup was interrupted; rerun first boot to resume"
    ;;
esac
hash="$(user_hash "$username")"
case "$hash" in ''|'!'*|'*') fail "account password is still locked" ;; esac

if ! grep -q '^wheel:' "$GROUP_FILE"; then
  addgroup -S wheel || fail "could not create the wheel group"
fi
if ! user_is_wheel "$username"; then
  addgroup "$username" wheel || fail "could not add the account to wheel"
fi

[ ! -e "$DOAS_DIR" ] && [ ! -L "$DOAS_DIR" ] || fail "doas drop-in directory is not permitted"
if [ -e "$DOAS_FILE" ] || [ -L "$DOAS_FILE" ]; then
  [ -f "$DOAS_FILE" ] && [ ! -L "$DOAS_FILE" ] || fail "doas configuration is not a regular file"
  [ "$(stat -c '%u' "$DOAS_FILE")" = "0" ] || fail "doas configuration is not root-owned"
  [ "$(stat -c '%a' "$DOAS_FILE")" = "400" ] || fail "doas configuration permissions are not 0400"
  doas_policy_is_exact || fail "unexpected doas policy; refusing to overwrite it"
else
  doas_tmp="$(mktemp "$DOAS_FILE.tmp.XXXXXX")"
  printf '%s\n' 'permit :wheel as root' > "$doas_tmp"
  chown root:root "$doas_tmp"
  chmod 0400 "$doas_tmp"
  sync
  mv -f "$doas_tmp" "$DOAS_FILE"
  sync
fi
doas -C "$DOAS_FILE" >/dev/null 2>&1 || fail "doas policy validation failed"

validate_account "$username" || fail "account invariants failed after provisioning"

marker_tmp="$(mktemp "$MARKER.tmp.XXXXXX")"
{
  printf '%s\n' 'schema=1'
  printf 'username=%s\n' "$username"
} > "$marker_tmp"
chown root:root "$marker_tmp"
chmod 0600 "$marker_tmp"
sync
mv -f "$marker_tmp" "$MARKER"
sync

validate_account "$username" || fail "final account validation failed"
printf '%s\n' 'RATTLE_FIRSTBOOT_COMPLETE'
exec "$GETTY_BIN" -L 115200 ttyS0 vt100

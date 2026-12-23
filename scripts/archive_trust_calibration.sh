#!/usr/bin/env bash
# Create and verify one signed Trust Calibration archive.
# Intended for a dedicated systemd service account; never deletes old archives.
set -Eeuo pipefail
umask 077

required_vars=(
  IOT_POSTGRES_URL
  IOT_TRUST_ARCHIVE_ROOT
  IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE
  IOT_TRUST_ARCHIVE_VERIFY_PUBLIC_KEY_FILE
  IOT_TRUST_ARCHIVE_KEY_ID
)
for name in "${required_vars[@]}"; do
  if [[ -z "${!name:-}" ]]; then
    printf 'error: required environment variable %s is not set\n' "$name" >&2
    exit 2
  fi
done

case "$IOT_TRUST_ARCHIVE_ROOT" in
  /*) ;;
  *)
    printf 'error: IOT_TRUST_ARCHIVE_ROOT must be an absolute path\n' >&2
    exit 2
    ;;
esac
if [[ "$IOT_TRUST_ARCHIVE_ROOT" == "/" ]]; then
  printf 'error: IOT_TRUST_ARCHIVE_ROOT must not be the filesystem root\n' >&2
  exit 2
fi

if [[ ! -x "$(command -v iot-integrity-trust-archive || true)" ]]; then
  printf 'error: iot-integrity-trust-archive is not installed in PATH\n' >&2
  exit 127
fi
if ! command -v flock >/dev/null 2>&1 || ! command -v stat >/dev/null 2>&1; then
  printf 'error: flock and stat are required on the archive host\n' >&2
  exit 127
fi

mkdir -p -- "$IOT_TRUST_ARCHIVE_ROOT"
if [[ -L "$IOT_TRUST_ARCHIVE_ROOT" || ! -d "$IOT_TRUST_ARCHIVE_ROOT" ]]; then
  printf 'error: archive root must be a regular directory, not a symlink\n' >&2
  exit 2
fi

root_mode="$(stat -c '%a' -- "$IOT_TRUST_ARCHIVE_ROOT")"
if (( (8#$root_mode & 077) != 0 )); then
  printf 'error: archive root permissions must exclude group and other access\n' >&2
  exit 2
fi

for key_file in "$IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE" "$IOT_TRUST_ARCHIVE_VERIFY_PUBLIC_KEY_FILE"; do
  if [[ -L "$key_file" || ! -f "$key_file" || ! -s "$key_file" ]]; then
    printf 'error: key path must be a non-empty regular, non-symlink file\n' >&2
    exit 2
  fi
done

private_mode="$(stat -c '%a' -- "$IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE")"
if (( (8#$private_mode & 077) != 0 )); then
  printf 'error: signing private key permissions must exclude group and other access\n' >&2
  exit 2
fi

exec 9> "$IOT_TRUST_ARCHIVE_ROOT/.trust-archive.lock"
chmod 600 "$IOT_TRUST_ARCHIVE_ROOT/.trust-archive.lock"
if ! flock -n 9; then
  printf 'error: another Trust archive operation is already running\n' >&2
  exit 75
fi

timestamp="$(date -u '+%Y%m%dT%H%M%SZ')"
archive_dir="$IOT_TRUST_ARCHIVE_ROOT/trust-calibration-$timestamp"
iot-integrity-trust-archive export \
  --postgres \
  --archive-dir "$archive_dir" \
  --signing-private-key "$IOT_TRUST_ARCHIVE_SIGNING_KEY_FILE" \
  --signing-key-id "$IOT_TRUST_ARCHIVE_KEY_ID"

iot-integrity-trust-archive verify \
  --archive-dir "$archive_dir" \
  --verification-public-key "$IOT_TRUST_ARCHIVE_VERIFY_PUBLIC_KEY_FILE" \
  --trusted-key-id "$IOT_TRUST_ARCHIVE_KEY_ID" \
  --require-signature

printf 'verified signed Trust Calibration archive: %s\n' "$archive_dir"

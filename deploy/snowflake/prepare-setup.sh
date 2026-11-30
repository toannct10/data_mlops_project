#!/usr/bin/env bash
# Create the service user's key pair (once) and a ready-to-run copy of the setup SQL.
# Both stay in ~/.snowflake, outside the repository. Run from Git Bash or Linux.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
dir="$HOME/.snowflake"
key="$dir/foody_portable.p8"
out="$dir/foody_portable_setup.sql"
mkdir -p "$dir"
umask 077
if [ ! -f "$key" ]; then
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$key"
  echo "Private key created: $key (never share or commit it)"
else
  echo "Reusing existing key: $key"
fi
public=$(openssl pkey -in "$key" -pubout | grep -v -- '-----' | tr -d '\r\n')
sed "s|__RSA_PUBLIC_KEY__|$public|" "$root/sql/snowflake/portable_setup.sql" >"$out"
echo "Open this file, review it, and run it in Snowsight: $out"

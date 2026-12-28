#!/bin/bash
# Build the optional exact-integer checker from the two pinned source distributions.
set -euo pipefail

if (( $# > 1 )); then
    printf '%s\n' 'Usage: bash tools/build_reference.sh [local-archive-directory]' >&2
    exit 2
fi
archives=''
if (( $# == 1 )); then
    archives="$(cd "$1" && pwd -P)"
fi

cd "$(dirname "$0")/.."
ROOT="$(pwd -P)"
BUILD="$ROOT/.reference"
PREFIX="$BUILD/local"
if [[ -e "$BUILD" || -L "$BUILD" ]]; then
    printf '%s\n' 'The .reference directory already exists. Use make lclaa-ntl PREFIX=.reference/local if the libraries are installed.' >&2
    exit 1
fi
gmp=gmp-6.3.0.tar.xz
ntl=ntl-11.6.0.tar.gz
if [[ -n "$archives" && ( ! -f "$archives/$gmp" || ! -f "$archives/$ntl" ) ]]; then
    printf '%s\n' "Expected $gmp and $ntl in $archives" >&2
    exit 1
fi
mkdir -p "$PREFIX"
cd "$BUILD"
if [[ -n "$archives" ]]; then
    cp "$archives/$gmp" "$archives/$ntl" .
else
    curl --fail --location --proto '=https' --proto-redir '=https' -o "$gmp" "https://ftp.gnu.org/gnu/gmp/$gmp"
    curl --fail --location --proto '=https' --proto-redir '=https' -o "$ntl" "https://libntl.org/$ntl"
fi
printf '%s\n' \
    "a3c2b80201b89e68616f4ad30bc66aee4927c3ce50e33929ca819d5c43538898  $gmp" \
    "bc0ef9aceb075a6a0673ac8d8f47d5f8458c72fe806e4468fbd5d3daff056182  $ntl" \
    | shasum -a 256 -c -
# Libtool may split install paths containing spaces. Keep its work tree short-lived.
python3 - "$BUILD" <<'PY_BUILD'
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

archives = Path(sys.argv[1])
target = archives / "local"

def build(path, options):
    for command in (["./configure", *options], ["make", "-j4"], ["make", "install"]):
        subprocess.run(command, cwd=path, check=True)

with tempfile.TemporaryDirectory(prefix="lclaa-ref-", dir="/tmp") as stage:
    work = Path(stage)
    prefix = work / "local"
    for name in ("gmp-6.3.0.tar.xz", "ntl-11.6.0.tar.gz"):
        subprocess.run(["tar", "-xf", archives / name], cwd=work, check=True)
    build(work / "gmp-6.3.0", [
        f"--prefix={prefix}", "--disable-shared", "--enable-static",
    ])
    build(work / "ntl-11.6.0" / "src", [
        f"PREFIX={prefix}", f"GMP_PREFIX={prefix}", "NTL_GMP_LIP=on",
        "CXX=clang++", "NATIVE=off", "SHARED=off",
    ])
    shutil.copytree(prefix / "include", target / "include")
    (target / "lib").mkdir()
    for name in ("libgmp.a", "libntl.a"):
        shutil.copy2(prefix / "lib" / name, target / "lib" / name)
PY_BUILD
cd "$ROOT"
make lclaa-ntl PREFIX=.reference/local

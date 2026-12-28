#!/bin/zsh
# Quick demonstration on macOS. The optional NTL/GMP run is documented separately.
set -eu
cd -- "${0:A:h}"
export PYTHONDONTWRITEBYTECODE=1
echo '1/2  編譯C++20程式並執行縮小規模的25項功能測試'
/usr/bin/make -B lclaa
./lclaa test small
echo '2/2  以Python重算隨附的公開樣本'
/usr/bin/python3 tests/verify_public.py --details
echo '快速示範完成。完整規模及NTL/GMP的操作方式請見docs/VERIFICATION.md。'

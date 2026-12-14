#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p bukti
rm -f bukti/smt-A.txt bukti/smt-B.txt bukti/smt-C.txt bukti/smt-D2-asli-bmc.txt
[ -f smt/LoyaltyRewardCore.sol ] || { echo "smt/LoyaltyRewardCore.sol hilang"; exit 1; }
SOLC=$(ls ~/.cache/hardhat-nodejs/compilers-v2/linux-amd64/solc-linux-amd64-v0.8.28* | head -1)
export LD_LIBRARY_PATH="$HOME/z3lib"
BASE=(--evm-version cancun --base-path . --include-path node_modules)
FILE=contracts/rewardspoint.sol

echo "=== E: model inti ==="
timeout 240 "$SOLC" "${BASE[@]}" --model-checker-engine chc --model-checker-solvers z3 \
  --model-checker-timeout 5000 --model-checker-targets assert,underflow,overflow,divByZero,outOfBounds \
  --model-checker-show-proved-safe --model-checker-show-unproved \
  smt/LoyaltyRewardCore.sol > bukti/smt-E-model-inti.txt 2>&1
echo "exit=$?  baris=$(wc -l < bukti/smt-E-model-inti.txt)"

echo "=== D1: kontrak asli, assert saja ==="
timeout 240 "$SOLC" "${BASE[@]}" --model-checker-engine chc --model-checker-solvers z3 \
  --model-checker-timeout 5000 --model-checker-targets assert \
  --model-checker-contracts "$FILE:LoyaltyRewardToken" \
  --model-checker-show-proved-safe --model-checker-show-unproved \
  $FILE > bukti/smt-D1-asli-chc.txt 2>&1
echo "exit=$?  baris=$(wc -l < bukti/smt-D1-asli-chc.txt)"

{ echo "##### E: model inti (smt/LoyaltyRewardCore.sol) #####"; cat bukti/smt-E-model-inti.txt
  echo; echo "##### D1: kontrak asli (contracts/rewardspoint.sol) #####"; cat bukti/smt-D1-asli-chc.txt
} > bukti/smtchecker.txt

echo "=== RINGKASAN E ==="
awk '/^(Warning|Info)/{h=$0} /-->/{print h" "$0}' bukti/smt-E-model-inti.txt | cut -c1-170
echo "=== RINGKASAN D1 ==="
awk '/^(Warning|Info)/{h=$0} /-->/{print h" "$0}' bukti/smt-D1-asli-chc.txt | cut -c1-170
grep -E "^(Warning|Error)" bukti/smt-D1-asli-chc.txt | cut -c1-170
echo "=== SELESAI ==="
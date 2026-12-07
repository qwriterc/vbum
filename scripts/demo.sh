#!/usr/bin/env bash
# تجربة المصنع من الطرفية: مشهد بدقيقة كاملة (1440 إطارًا، 720x1280).
# الاستخدام:  bash scripts/demo.sh            فيديو كامل بدقيقة
#             bash scripts/demo.sh --clip     مقطع ثانيتين للفحص السريع فقط
set -euo pipefail
cd "$(dirname "$0")/.."

scene="examples/04_one_minute_demo.json"
args=()
if [ "${1:-}" = "--clip" ]; then
  args=(--start 1 --end 48)      # أول ثانيتين
fi

python3 -m factory check "$scene"
python3 -m factory preview "$scene"
python3 -m factory render "$scene" "${args[@]}" --gpu

echo
echo "افتح output/04_one_minute_demo/preview.html"

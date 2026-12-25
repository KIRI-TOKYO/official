#!/bin/bash
# 作業環境の準備（新しいセッションで最初に1回だけ実行）
set -e
cd "$(dirname "$0")"
pip install --break-system-packages -q faster-whisper pillow numpy pykakasi
pip install --break-system-packages -q torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
mkdir -p fonts
for w in Regular Bold Black; do
  [ -f fonts/ZenMaruGothic-$w.ttf ] || curl -sSL -o fonts/ZenMaruGothic-$w.ttf \
    "https://raw.githubusercontent.com/google/fonts/main/ofl/zenmarugothic/ZenMaruGothic-$w.ttf"
done
# キーワード用：コーポレート・ロゴ（LOGOTYPE.JP、SIL Open Font License）
if [ ! -f fonts/Corporate-Logo-Bold-ver3.otf ]; then
  curl -sSL -o fonts/cl.zip https://logotype.jp/wp-content/uploads/2022/10/Corporate-Logo-Bold-ver3.zip
  python3 -c "import zipfile;z=zipfile.ZipFile('fonts/cl.zip');open('fonts/Corporate-Logo-Bold-ver3.otf','wb').write(z.read('Corporate-Logo-Bold-ver3/Corporate-Logo-Bold-ver3.otf'))"
  rm -f fonts/cl.zip
fi
# 背景の入れかえ（tools/bgswap.py）用：MediaPipe と人物セグメンテーションのモデル
pip install -q mediapipe "rembg[cpu]" 2>/dev/null
command -v apt-get >/dev/null && (apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || true)
mkdir -p models
[ -f models/selfie_multiclass.tflite ] || curl -sSL -o models/selfie_multiclass.tflite https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite
# 通常のテロップのフォント：BIZ UDPゴシック（「そ」が教科書と同じ形。依頼者の希望）
for w in Bold Regular; do [ -f fonts/BIZUDPGothic-$w.ttf ] || curl -sSL -o fonts/BIZUDPGothic-$w.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/bizudpgothic/BIZUDPGothic-$w.ttf; done
echo "準備OK"

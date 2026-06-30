#!/usr/bin/env bash
# Reelvend 服务器一键冒烟测试：装环境 -> 真实 Gemini 出脚本 -> 合成成片
# 用法：  GEMINI_API_KEY=你的key  bash deploy_test.sh
set -e

if [ -z "$DASHSCOPE_API_KEY" ] && [ -z "$GEMINI_API_KEY" ]; then
  echo "!! 请这样运行：  DASHSCOPE_API_KEY=sk-...你的key  bash deploy_test.sh"; exit 1
fi

echo "== 1/4 安装系统依赖 (python, ffmpeg) =="
sudo apt-get update -qq
sudo apt-get install -y -qq python3-pip python3-venv ffmpeg

echo "== 2/4 建虚拟环境 + 装 Python 依赖 =="
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q httpx

echo "== 3/4 运行真实 Gemini 测试 =="
export PYTHONPATH=.
export GEMINI_MODEL="${GEMINI_MODEL:-gemini-2.5-flash}"
python run_real_test.py

echo "== 4/4 启动预览（在浏览器看成片）=="
echo "成片已生成在 out_real/ 。运行下面命令可在浏览器预览："
echo "   cd $(pwd) && python3 -m http.server 8080 --directory out_real"
echo "然后浏览器打开： http://你的服务器IP:8080/  （需在阿里云防火墙放行 8080 端口）"

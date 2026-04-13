# simple-client-for-mimotts

一个基于 Python + Tkinter 的 MiMo 文字转语音（TTS）桌面客户端，支持大段文本粘贴、音色选择、风格控制以及生成后直接在软件内播放。

## 功能特性

- **大段文本输入**：支持直接粘贴、从文件加载、清空和字数统计
- **音色与格式**：可选音色（`default_zh` / `default_en` / `mimo_default`）和输出格式（`wav` / `mp3`）
- **风格控制**：内置常用风格标签（开心、悲伤、东北话、四川话、变快、变慢等），也支持自定义风格描述
- **API 配置外置**：`API Key` 与 `Base URL` 从 `.env` 文件读取，安全且便于管理
- **生成后直听**：Windows 下 `wav` 文件支持在软件内直接播放（异步，不阻塞界面）
- **4K 高分屏适配**：自动 DPI 感知，输入框字体单独放大，界面在高分屏上清晰可读

## 安装与运行

本项目使用 [uv](https://github.com/astral-sh/uv) 管理依赖。

```bash
# 1. 安装依赖
uv sync

# 2. 配置 API Key（已提供 .env 模板，直接编辑即可）
# 文件：.env
# MIMO_API_KEY=your_api_key_here
# MIMO_BASE_URL=https://token-plan-cn.xiaomimimo.com/v1

# 3. 运行
uv run mimotts.py
```

## 项目结构

```
.
├── mimotts.py      # 主程序（GUI + API 调用）
├── .env            # API 配置文件（已加入 .gitignore）
├── pyproject.toml  # 项目依赖配置
├── uv.lock         # uv 锁定文件
└── output/         # 生成音频默认保存目录
```

## 使用说明

1. 启动软件后，`.env` 中的 `API Key` 会自动加载到界面。
2. 在左侧输入框粘贴或输入要合成的文本。
3. 在右侧选择音色、输出格式和风格标签，点击底部【生成语音】。
4. 生成成功后：
   - 音频自动保存到 `output/` 目录
   - 点击底部【播放】按钮可直接收听（仅限 WAV 格式在 Windows 下）
   - 点击【打开输出目录】可快速定位文件

## 环境要求

- Python >= 3.14
- Windows（推荐，支持软件内播放和 DPI 自动适配）

## 许可证

MIT

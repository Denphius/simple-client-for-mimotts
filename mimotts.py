#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MiMo TTS 简易客户端
功能：支持大段文本粘贴、音色选择、风格控制、语速调节
依赖：pip install requests
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import requests
import json
import base64
import os
import threading
import re
from datetime import datetime
from dotenv import load_dotenv

class MimoTTSClient:
    def __init__(self, api_key, base_url=None):
        self.api_key = api_key
        self.base_url = base_url or "https://token-plan-cn.xiaomimimo.com/v1"
    
    def synthesize(self, text, voice="default_zh", audio_format="wav", style=None):
        """
        调用 MiMo TTS API
        style: 风格描述，如"开心"、"东北话"、"变快"等
        """
        # 如果有风格描述，添加到文本前
        if style and style.strip():
            text = f"<style>{style}</style>{text}"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "mimo-v2-tts",
            "messages": [
                {"role": "user", "content": "请合成以下文本"},
                {"role": "assistant", "content": text}
            ],
            "audio": {
                "format": audio_format,
                "voice": voice
            }
        }
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code != 200:
            raise Exception(f"API 错误: {response.status_code} - {response.text}")

        data = response.json()

        # 优先尝试标准 audio 字段
        try:
            audio_b64 = data['choices'][0]['message']['audio']['data']
        except (KeyError, TypeError):
            audio_b64 = None

        # 备选：audio 字段可能直接是 base64 字符串或 data URI
        if audio_b64 is None:
            msg = data.get('choices', [{}])[0].get('message', {})
            for key in ('audio', 'content'):
                val = msg.get(key)
                if isinstance(val, str) and val:
                    # data URI: data:audio/wav;base64,xxxxx
                    m = re.match(r'data:[^;]+;base64,(.+)', val)
                    if m:
                        audio_b64 = m.group(1)
                    else:
                        audio_b64 = val
                    break

        if not audio_b64:
            raise Exception(f"API 返回中未找到音频数据，响应内容:\n{json.dumps(data, ensure_ascii=False, indent=2)[:500]}")

        audio_data = base64.b64decode(audio_b64)
        if len(audio_data) == 0:
            raise Exception("API 返回的音频数据为空（0 字节）")

        return audio_data

class MimoTTSGUI:
    def __init__(self, root, scale=1.0):
        self.root = root
        self.scale = scale
        self.root.title("MiMo TTS 客户端 v1.0")
        self.root.geometry(f"{int(900 * scale)}x{int(700 * scale)}")
        self.root.minsize(int(800 * scale), int(600 * scale))

        # 样式
        self.style = ttk.Style()
        btn_font = ('微软雅黑', int(10 * scale))
        lbl_font = ('微软雅黑', int(10 * scale))
        self.style.configure('TButton', font=btn_font)
        self.style.configure('TLabel', font=lbl_font)
        self.style.configure('TLabelframe.Label', font=lbl_font)

        self.setup_ui()
        
        # 输出目录
        self.output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
        os.makedirs(self.output_dir, exist_ok=True)

        # 音频播放
        self.last_audio_path = None

    def setup_ui(self):
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # === API 配置区域（从 .env 读取） ===
        api_frame = ttk.LabelFrame(main_frame, text="API 配置（读取自 .env）", padding="5")
        api_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))

        ttk.Label(api_frame, text="API Key:").grid(row=0, column=0, sticky=tk.W)
        self.api_key_var = tk.StringVar(value=os.getenv("MIMO_API_KEY", ""))
        self.api_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*")
        self.api_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)

        ttk.Button(api_frame, text="显示/隐藏", command=self.toggle_api_visibility).grid(row=0, column=2, padx=5)

        api_frame.columnconfigure(1, weight=1)
        
        # === 文本输入区域（左侧大区域） ===
        text_frame = ttk.LabelFrame(main_frame, text="输入文本（支持大段文字粘贴）", padding="5")
        text_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        
        self.text_input = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            width=50,
            height=20,
            font=('微软雅黑', int(14 * self.scale)),
            padx=5,
            pady=5
        )
        self.text_input.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 文本工具栏
        text_toolbar = ttk.Frame(text_frame)
        text_toolbar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        ttk.Button(text_toolbar, text="清空", command=self.clear_text).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(text_toolbar, text="粘贴", command=self.paste_text).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(text_toolbar, text="加载文件", command=self.load_file).pack(side=tk.LEFT)
        ttk.Label(text_toolbar, text="字数统计:").pack(side=tk.LEFT, padx=(20, 0))
        self.char_count_label = ttk.Label(text_toolbar, text="0")
        self.char_count_label.pack(side=tk.LEFT)
        
        self.text_input.bind('<KeyRelease>', self.update_char_count)
        self.text_input.bind('<<Paste>>', lambda e: self.root.after(1, self.update_char_count))
        
        # === 参数设置区域（右侧） ===
        param_frame = ttk.LabelFrame(main_frame, text="参数设置", padding="10")
        param_frame.grid(row=1, column=1, sticky=(tk.N, tk.S), padx=(5, 0))
        param_frame.columnconfigure(1, weight=1)
        
        row = 0
        
        # 音色选择
        ttk.Label(param_frame, text="音色:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.voice_var = tk.StringVar(value="default_zh")
        voice_combo = ttk.Combobox(param_frame, textvariable=self.voice_var, state="readonly")
        voice_combo['values'] = ("default_zh", "default_en", "mimo_default")
        voice_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # 输出格式
        ttk.Label(param_frame, text="输出格式:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.format_var = tk.StringVar(value="wav")
        format_combo = ttk.Combobox(param_frame, textvariable=self.format_var, state="readonly")
        format_combo['values'] = ("wav", "mp3")
        format_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # 风格标签
        ttk.Label(param_frame, text="风格标签:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.style_var = tk.StringVar()
        style_combo = ttk.Combobox(param_frame, textvariable=self.style_var)
        style_combo['values'] = ("无", "开心", "悲伤", "生气", "悄悄话", "夹子音", "东北话", "四川话", "河南话", "粤语", "台湾腔", "变快", "变慢", "唱歌")
        style_combo.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # 自定义风格描述（高级）
        ttk.Label(param_frame, text="自定义描述:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.custom_style_var = tk.StringVar()
        ttk.Entry(param_frame, textvariable=self.custom_style_var, width=20).grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1
        
        # 分隔线
        ttk.Separator(param_frame, orient=tk.HORIZONTAL).grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1
        
        # 提示说明
        hint_text = """提示：
• 风格标签会自动添加<style>标记
• 自定义描述支持组合，如："东北话 变快"
• 文本中可用（呼吸）（停顿）等标签
• 大段文字建议分段合成"""
        hint_label = ttk.Label(param_frame, text=hint_text, wraplength=int(200 * self.scale), justify=tk.LEFT, foreground="gray")
        hint_label.grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        row += 1
        
        # === 底部操作区域 ===
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.status_var = tk.StringVar(value="就绪")
        status_label = ttk.Label(bottom_frame, textvariable=self.status_var, font=('微软雅黑', int(9 * self.scale)))
        status_label.pack(side=tk.LEFT)

        self.play_btn = ttk.Button(bottom_frame, text="播放", command=self.play_audio, state=tk.DISABLED)
        self.play_btn.pack(side=tk.RIGHT, padx=5)

        ttk.Button(bottom_frame, text="打开输出目录", command=self.open_output_dir).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom_frame, text="生成语音", command=self.generate_speech, style='Accent.TButton').pack(side=tk.RIGHT)
        
        # 进度条
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 布局权重
        main_frame.columnconfigure(0, weight=3)  # 文本区占 3
        main_frame.columnconfigure(1, weight=1)    # 参数区占 1
        main_frame.rowconfigure(1, weight=1)       # 中间行可扩展
    
    def toggle_api_visibility(self):
        """切换 API Key 显示/隐藏"""
        if self.api_entry.cget('show') == '*':
            self.api_entry.config(show='')
        else:
            self.api_entry.config(show='*')
    
    def update_char_count(self, event=None):
        """更新字数统计"""
        count = len(self.text_input.get(1.0, tk.END).strip())
        self.char_count_label.config(text=str(count))
    
    def clear_text(self):
        """清空文本"""
        self.text_input.delete(1.0, tk.END)
        self.update_char_count()
    
    def paste_text(self):
        """从剪贴板粘贴"""
        try:
            text = self.root.clipboard_get()
            self.text_input.insert(tk.INSERT, text)
            self.update_char_count()
        except:
            pass
    
    def load_file(self):
        """从文件加载文本"""
        file_path = filedialog.askopenfilename(
            title="选择文本文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.text_input.delete(1.0, tk.END)
                self.text_input.insert(1.0, content)
                self.update_char_count()
                self.status_var.set(f"已加载: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("错误", f"无法读取文件: {e}")
    
    def open_output_dir(self):
        """打开输出目录"""
        os.startfile(self.output_dir) if os.name == 'nt' else os.system(f'open "{self.output_dir}"')

    def play_audio(self):
        """播放最近一次生成的音频（WAV 用 winsound 异步播放，MP3 用系统默认播放器）"""
        path = self.last_audio_path
        if not path or not os.path.exists(path):
            messagebox.showwarning("提示", "没有可播放的音频")
            return

        ext = os.path.splitext(path)[1].lower()
        try:
            if os.name == 'nt' and ext == '.wav':
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                self.status_var.set(f"正在播放: {os.path.basename(path)}")
            else:
                # 退化为系统默认播放器
                os.startfile(path) if os.name == 'nt' else os.system(f'open "{path}"')
        except Exception as e:
            messagebox.showerror("播放失败", f"无法播放音频:\n{e}")
    
    def generate_speech(self):
        """生成语音（后台线程执行）"""
        text = self.text_input.get(1.0, tk.END).strip()
        if not text:
            messagebox.showwarning("提示", "请输入要合成的文本")
            return
        
        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showwarning("提示", "请输入 API Key")
            return
        
        # 获取参数
        voice = self.voice_var.get()
        fmt = self.format_var.get()
        
        # 处理风格
        style = self.style_var.get()
        custom_style = self.custom_style_var.get().strip()
        if style == "无":
            style = ""
        if custom_style:
            style = f"{style} {custom_style}".strip() if style else custom_style
        
        # 启动后台线程
        self.progress.start()
        self.status_var.set("正在生成...")
        thread = threading.Thread(
            target=self._do_generate,
            args=(api_key, text, voice, fmt, style)
        )
        thread.daemon = True
        thread.start()
    
    def _do_generate(self, api_key, text, voice, fmt, style):
        """实际生成逻辑（在后台线程）"""
        try:
            client = MimoTTSClient(api_key, base_url=os.getenv("MIMO_BASE_URL"))
            audio_data = client.synthesize(text, voice, fmt, style)
            
            # 生成文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_text = text[:20].replace('/', '_').replace('\\', '_')
            filename = f"mimo_{timestamp}_{safe_text}.{fmt}"
            filepath = os.path.join(self.output_dir, filename)
            
            # 保存
            with open(filepath, 'wb') as f:
                f.write(audio_data)
            
            # 回到主线程更新 UI
            self.root.after(0, lambda: self._on_generate_success(filepath, len(text)))
            
        except Exception as e:
            self.root.after(0, lambda: self._on_generate_error(str(e)))
    
    def _on_generate_success(self, filepath, char_count):
        """生成成功回调"""
        self.progress.stop()
        self.last_audio_path = filepath
        self.play_btn.config(state=tk.NORMAL)
        self.status_var.set(f"生成成功！保存至: {os.path.basename(filepath)}")
        messagebox.showinfo(
            "生成成功",
            f"音频已保存至:\n{filepath}\n\n"
            f"字数: {char_count}\n"
            f"文件大小: {os.path.getsize(filepath)/1024:.1f} KB"
        )
    
    def _on_generate_error(self, error_msg):
        """生成失败回调"""
        self.progress.stop()
        self.status_var.set("生成失败")
        messagebox.showerror("错误", f"生成失败:\n{error_msg}")

def main():
    # 加载 .env 环境变量
    load_dotenv()

    # 设置 DPI 感知（Windows）—必须在创建 Tk 窗口前调用
    scale = 1.0
    if os.name == 'nt':
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass

    root = tk.Tk()

    if os.name == 'nt':
        try:
            from ctypes import windll
            dpi = windll.user32.GetDpiForWindow(root.winfo_id())
            scale = dpi / 96.0
        except Exception:
            pass

    app = MimoTTSGUI(root, scale=scale)
    root.mainloop()

if __name__ == "__main__":
    main()
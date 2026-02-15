# -*- coding: utf-8 -*-
"""
Feather Viewer

功能：
1) 查看 Feather 文件
2) 拖拽文件到窗口/路径框自动加载（需 tkinterdnd2）
3) 中文表头
4) 序号列
5) 分页显示
"""

from __future__ import annotations

import argparse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd

APP_VERSION = "1.0.1"
APP_AUTHOR = "QQ751680280"
INITIAL_WINDOW_WIDTH = 1280
INITIAL_WINDOW_HEIGHT = 760
MIN_WINDOW_WIDTH = 960
MIN_WINDOW_HEIGHT = 600

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD  # type: ignore[reportMissingImports]
except Exception:
    DND_FILES = None
    TkinterDnD = None


CN_HEADER_MAP = {
    "ts": "时间戳",
    "time": "时间",
    "open": "开盘价",
    "high": "最高价",
    "low": "最低价",
    "close": "收盘价",
    "volume": "成交量",
    "volume_usdt": "成交额(USDT)",
}


class FeatherViewerApp:
    def __init__(self, root: tk.Tk, file_path: str | None = None, page_size: int = 200) -> None:
        self.root = root
        self.root.title(f"Feather 查看器 v{APP_VERSION}")
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        self.page_size = max(1, page_size)
        self.df: pd.DataFrame | None = None
        self.current_file: Path | None = None
        self.current_page = 0
        self.total_pages = 1
        self.topmost_var = tk.BooleanVar(value=False)

        self._build_ui()
        if file_path:
            self.load_file(Path(file_path))

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill=tk.X)

        self.path_var = tk.StringVar()
        self.path_entry = ttk.Entry(top, textvariable=self.path_var)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Button(top, text="选择文件", command=self._choose_file).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(top, text="加载", command=self._load_from_input).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Checkbutton(top, text="置顶", variable=self.topmost_var, command=self._toggle_topmost).pack(side=tk.LEFT)

        if DND_FILES is not None:
            self._enable_drag_drop()

        info = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        info.pack(fill=tk.X)
        dnd_tip = "已启用拖拽" if DND_FILES is not None else "未启用拖拽（可安装 tkinterdnd2）"
        self.info_var = tk.StringVar(value=f"未加载文件 | {dnd_tip} | 作者：{APP_AUTHOR}")
        ttk.Label(info, textvariable=self.info_var).pack(side=tk.LEFT)

        table_wrap = ttk.Frame(self.root, padding=(8, 0, 8, 0))
        table_wrap.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(table_wrap, show="headings")

        yscroll = ttk.Scrollbar(table_wrap, orient=tk.VERTICAL, command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_wrap, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_wrap.columnconfigure(0, weight=1)
        table_wrap.rowconfigure(0, weight=1)

        pager = ttk.Frame(self.root, padding=8)
        pager.pack(fill=tk.X)
        ttk.Button(pager, text="上一页", command=self.prev_page).pack(side=tk.LEFT)
        ttk.Button(pager, text="下一页", command=self.next_page).pack(side=tk.LEFT, padx=(8, 0))
        self.page_var = tk.StringVar(value="第 0/0 页")
        ttk.Label(pager, textvariable=self.page_var).pack(side=tk.LEFT, padx=(12, 0))

    def _enable_drag_drop(self) -> None:
        try:
            self.path_entry.drop_target_register(DND_FILES)
            self.path_entry.dnd_bind("<<Drop>>", self._on_drop_file)
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self._on_drop_file)
        except Exception:
            pass

    def _toggle_topmost(self) -> None:
        self.root.attributes("-topmost", self.topmost_var.get())

    @staticmethod
    def _extract_dropped_file_path(raw: str) -> str:
        text = (raw or "").strip()
        if not text:
            return ""
        try:
            parts = tk.Tcl().splitlist(text)
            if parts:
                text = parts[0]
        except Exception:
            if text.startswith("{") and text.endswith("}"):
                text = text[1:-1]
        return text.strip().strip('"')

    def _on_drop_file(self, event) -> None:
        path = self._extract_dropped_file_path(getattr(event, "data", ""))
        if not path:
            return
        self.path_var.set(path)
        self.load_file(Path(path))

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title="选择 Feather 文件",
            filetypes=[("Feather 文件", "*.feather"), ("所有文件", "*.*")],
        )
        if path:
            self.path_var.set(path)
            self.load_file(Path(path))

    def _load_from_input(self) -> None:
        raw = self.path_var.get().strip()
        if not raw:
            messagebox.showwarning("提示", "请先输入或选择文件路径。")
            return
        self.load_file(Path(raw))

    def load_file(self, file_path: Path) -> None:
        try:
            resolved = file_path.resolve()
            if not resolved.exists():
                messagebox.showerror("错误", f"文件不存在：{resolved}")
                return
            df = pd.read_feather(resolved)
        except Exception as exc:
            messagebox.showerror("读取失败", f"读取 Feather 失败：\n{exc}")
            return

        self.df = df
        self.current_file = resolved
        self.current_page = 0
        self.total_pages = (len(df) + self.page_size - 1) // self.page_size if len(df) > 0 else 1
        self.path_var.set(str(resolved))
        self._render_page()

    def _render_page(self) -> None:
        if self.df is None:
            return

        df = self.df
        data_columns = list(df.columns)
        view_columns = ["_idx"] + data_columns

        self.tree.delete(*self.tree.get_children())
        self.tree.configure(columns=view_columns)

        self.tree.heading("_idx", text="序号")
        self.tree.column("_idx", width=80, stretch=False, anchor=tk.CENTER)

        for col in data_columns:
            self.tree.heading(col, text=CN_HEADER_MAP.get(col, col))
            self.tree.column(col, width=120, stretch=True, anchor=tk.CENTER)

        start = self.current_page * self.page_size
        end = min(start + self.page_size, len(df))
        page_df = df.iloc[start:end]

        for row_idx, (_, row) in enumerate(page_df.iterrows(), start=start + 1):
            values = [row_idx] + [row[col] for col in data_columns]
            self.tree.insert("", tk.END, values=values)

        self.page_var.set(f"第 {self.current_page + 1}/{self.total_pages} 页")
        dnd_tip = "已启用拖拽" if DND_FILES is not None else "未启用拖拽（可安装 tkinterdnd2）"
        self.info_var.set(
            f"文件：{self.current_file} | 总行数：{len(df)} | 列数：{len(data_columns)} | 每页：{self.page_size} | {dnd_tip} | 作者：{APP_AUTHOR}"
        )

    def prev_page(self) -> None:
        if self.df is None:
            return
        if self.current_page > 0:
            self.current_page -= 1
            self._render_page()

    def next_page(self) -> None:
        if self.df is None:
            return
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self._render_page()


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Feather 查看器 v{APP_VERSION}")
    parser.add_argument("--file", type=str, default="", help="要打开的 Feather 文件路径")
    parser.add_argument("--page-size", type=int, default=200, help="每页显示行数，默认 200")
    args = parser.parse_args()

    root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    window_width = max(MIN_WINDOW_WIDTH, INITIAL_WINDOW_WIDTH)
    window_height = max(MIN_WINDOW_HEIGHT, INITIAL_WINDOW_HEIGHT)
    # 防止窗口尺寸超过屏幕（超小分辨率场景）
    window_width = min(window_width, screen_width)
    window_height = min(window_height, screen_height)
    x = max(0, (screen_width - window_width) // 2)
    y = max(0, (screen_height - window_height) // 2)
    root.geometry(f"{window_width}x{window_height}+{x}+{y}")
    app = FeatherViewerApp(root=root, file_path=args.file or None, page_size=args.page_size)
    root.after(50, lambda: app._load_from_input() if args.file else None)
    root.mainloop()


if __name__ == "__main__":
    main()

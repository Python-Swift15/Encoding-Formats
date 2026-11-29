import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import unicodedata

ENCODINGS = [
    "utf-8",
    "utf-8-sig",
    "utf-16",
    "utf-16-le",
    "utf-16-be",
    "utf-32",
    "ascii",
    "latin-1 (iso-8859-1)",
    "cp1252 (Windows Western)",
    "cp437 (DOS)",
    "gbk (Simplified Chinese)",
    "big5 (Traditional Chinese)",
    "shift_jis (Japanese)",
    "euc-kr (Korean)",
]

ERROR_MODES = ["strict", "replace", "ignore", "backslashreplace", "xmlcharrefreplace"]

PRESETS = {
    "Multilingual + Emoji (Singapore Mix)": "Hello 世界! Selamat datang 🇸🇬 Café naïve 🚀✨",
    "Accented European": "Crème brûlée, jalapeño, naïve façade, über €100",
    "CJK & Symbols": "中文测试 • 日本語テスト • 한국어 • ∑ ∞ ≈ ≠",
    "Pure ASCII": "Python 3.12 encoding showroom: ABC 123 !@#",
    "Mojibake Classic": "CafÃ© â€” â€œHelloâ€\x9d ðŸš€",
}

THEMES = {
    "Dark Studio": {
        "bg": "#1e1e2e",
        "panel": "#28283d",
        "fg": "#cdd6f4",
        "muted": "#a6adc8",
        "accent": "#89b4fa",
        "accent_fg": "#11111b",
        "entry_bg": "#181825",
        "entry_fg": "#f5e0dc",
        "border": "#45475a",
        "select": "#313244",
    },
    "Light Lab": {
        "bg": "#f4f6f9",
        "panel": "#ffffff",
        "fg": "#1f2937",
        "muted": "#6b7280",
        "accent": "#2563eb",
        "accent_fg": "#ffffff",
        "entry_bg": "#f9fafb",
        "entry_fg": "#111827",
        "border": "#d1d5db",
        "select": "#e5e7eb",
    },
    "Matrix Terminal": {
        "bg": "#0b0f0c",
        "panel": "#111a13",
        "fg": "#4ade80",
        "muted": "#22c55e",
        "accent": "#22c55e",
        "accent_fg": "#052e16",
        "entry_bg": "#060907",
        "entry_fg": "#86efac",
        "border": "#166534",
        "select": "#14532d",
    },
}


def clean_enc_name(label: str) -> str:
    return label.split(" ")[0]


def get_unicode_name(ch: str) -> str:
    try:
        return unicodedata.name(ch)
    except ValueError:
        cp = ord(ch)
        if cp < 32 or cp == 127:
            return f"CONTROL CHARACTER (0x{cp:02X})"
        return "UNNAMED / PRIVATE USE"


class EncodingShowroomApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Text Encoding & Byte Pattern Showroom")
        self.root.geometry("1280x850")
        self.root.minsize(1060, 720)

        # State variables
        self.src_enc_var = tk.StringVar(value=ENCODINGS[0])
        self.dst_enc_var = tk.StringVar(value=ENCODINGS[8])  # Default cp1252 to demonstrate mojibake
        self.encode_err_var = tk.StringVar(value="replace")
        self.decode_err_var = tk.StringVar(value="replace")
        self.preset_var = tk.StringVar(value=list(PRESETS.keys())[0])
        self.theme_var = tk.StringVar(value="Dark Studio")
        self.color_mode_var = tk.StringVar(value="Byte Value Heatmap")
        self.cell_size_var = tk.IntVar(value=28)
        self.show_hex_labels_var = tk.BooleanVar(value=True)
        self.uppercase_hex_var = tk.BooleanVar(value=True)
        self.byte_sep_var = tk.StringVar(value="Space")
        self.char_filter_var = tk.StringVar(value="")

        self.last_encoded_bytes = b""
        self.byte_to_char_map: list[tuple[int, str]] = []
        self.tile_rects: dict[int, int] = {}
        self.hovered_tile: int | None = None

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self._build_ui()
        self._apply_theme()
        self._load_preset()
        self.refresh_all()

    def _build_ui(self):
        # Top Toolbar
        self.top_bar = tk.Frame(self.root, pady=8, padx=12)
        self.top_bar.pack(fill="x")

        tk.Label(self.top_bar, text="Preset Text:", font=("Segoe UI", 10, "bold")).pack(side="left")
        preset_cb = ttk.Combobox(
            self.top_bar, textvariable=self.preset_var, values=list(PRESETS.keys()), width=32, state="readonly"
        )
        preset_cb.pack(side="left", padx=(6, 12))
        preset_cb.bind("<<ComboboxSelected>>", lambda e: self._load_preset())

        self.btn_open = tk.Button(self.top_bar, text="📂 Open File...", command=self._open_file, relief="flat", padx=10, pady=3)
        self.btn_open.pack(side="left", padx=4)

        self.btn_save = tk.Button(self.top_bar, text="💾 Export Raw Bytes...", command=self._save_bytes, relief="flat", padx=10, pady=3)
        self.btn_save.pack(side="left", padx=4)

        self.btn_copy = tk.Button(self.top_bar, text="📋 Copy Python Code", command=self._copy_snippet, relief="flat", padx=10, pady=3)
        self.btn_copy.pack(side="left", padx=4)

        # Theme selector on right
        theme_cb = ttk.Combobox(
            self.top_bar, textvariable=self.theme_var, values=list(THEMES.keys()), width=16, state="readonly"
        )
        theme_cb.pack(side="right", padx=(6, 0))
        theme_cb.bind("<<ComboboxSelected>>", lambda e: self._apply_theme())
        tk.Label(self.top_bar, text="Theme:", font=("Segoe UI", 10, "bold")).pack(side="right")

        # Main Paned Layout
        self.main_paned = ttk.PanedWindow(self.root, orient="horizontal")
        self.main_paned.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # ================= LEFT COLUMN =================
        self.left_frame = tk.Frame(self.main_paned, padx=10, pady=8)
        self.main_paned.add(self.left_frame, weight=1)

        input_hdr = tk.Frame(self.left_frame)
        input_hdr.pack(fill="x")
        tk.Label(input_hdr, text="1. Original Unicode Text (Python str)", font=("Segoe UI", 11, "bold")).pack(side="left")
        self.btn_clear = tk.Button(input_hdr, text="Clear", command=self._clear_input, relief="flat", padx=8, font=("Segoe UI", 8))
        self.btn_clear.pack(side="right")

        self.input_text = tk.Text(self.left_frame, height=5, font=("Consolas", 12), wrap="word", undo=True, relief="flat", padx=8, pady=6)
        self.input_text.pack(fill="x", pady=(4, 10))
        self.input_text.bind("<KeyRelease>", lambda e: self.refresh_all())

        # Pipeline Controls Box
        self.ctrl_box = tk.LabelFrame(self.left_frame, text="2. Encode & Decode Simulation Pipeline", padx=10, pady=10, font=("Segoe UI", 10, "bold"))
        self.ctrl_box.pack(fill="x", pady=(0, 10))

        tk.Label(self.ctrl_box, text="Encode Text As:").grid(row=0, column=0, sticky="w", pady=4)
        src_cb = ttk.Combobox(self.ctrl_box, textvariable=self.src_enc_var, values=ENCODINGS, width=25, state="readonly")
        src_cb.grid(row=0, column=1, sticky="w", padx=6)
        src_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        tk.Label(self.ctrl_box, text="Encode Errors:").grid(row=0, column=2, sticky="w", padx=(10, 0))
        enc_err_cb = ttk.Combobox(
            self.ctrl_box, textvariable=self.encode_err_var, values=ERROR_MODES, width=15, state="readonly"
        )
        enc_err_cb.grid(row=0, column=3, sticky="w", padx=6)
        enc_err_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        tk.Label(self.ctrl_box, text="Decode Bytes As:").grid(row=1, column=0, sticky="w", pady=4)
        dst_cb = ttk.Combobox(self.ctrl_box, textvariable=self.dst_enc_var, values=ENCODINGS, width=25, state="readonly")
        dst_cb.grid(row=1, column=1, sticky="w", padx=6)
        dst_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        tk.Label(self.ctrl_box, text="Decode Errors:").grid(row=1, column=2, sticky="w", padx=(10, 0))
        dec_err_cb = ttk.Combobox(
            self.ctrl_box, textvariable=self.decode_err_var, values=ERROR_MODES[:3], width=15, state="readonly"
        )
        dec_err_cb.grid(row=1, column=3, sticky="w", padx=6)
        dec_err_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        btn_row = tk.Frame(self.ctrl_box)
        btn_row.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        btn_row.columnconfigure(0, weight=3)
        btn_row.columnconfigure(1, weight=1)

        self.btn_fix = tk.Button(
            btn_row,
            text="✨ Match Decode = Encode (Fix Mojibake)",
            command=self._sync_encodings,
            relief="flat",
            pady=4,
            font=("Segoe UI", 9, "bold"),
        )
        self.btn_fix.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.btn_swap = tk.Button(
            btn_row,
            text="⇄ Swap Encodings",
            command=self._swap_encodings,
            relief="flat",
            pady=4,
            font=("Segoe UI", 9),
        )
        self.btn_swap.grid(row=0, column=1, sticky="ew")

        # Decoded Output Preview
        tk.Label(
            self.left_frame,
            text="3. Resulting Decoded Output (Simulated Read)",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")
        self.output_text = tk.Text(self.left_frame, height=5, font=("Consolas", 12), wrap="word", state="disabled", relief="flat", padx=8, pady=6)
        self.output_text.pack(fill="x", pady=(4, 8))

        # Stats Bar
        self.stats_label = tk.Label(self.left_frame, text="", font=("Consolas", 9), justify="left", anchor="w")
        self.stats_label.pack(fill="x", pady=(0, 8))

        # Live Python Code Preview
        tk.Label(self.left_frame, text="4. Live Python Code Equivalent", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.code_preview = tk.Text(self.left_frame, height=5, font=("Consolas", 10), wrap="none", state="disabled", relief="flat", padx=8, pady=6)
        self.code_preview.pack(fill="both", expand=True, pady=(4, 0))

        # ================= RIGHT COLUMN =================
        self.right_frame = tk.Frame(self.main_paned, padx=10, pady=8)
        self.main_paned.add(self.right_frame, weight=1)

        self.notebook = ttk.Notebook(self.right_frame)
        self.notebook.pack(fill="both", expand=True)

        # TAB 1: Visual Byte Matrix ("Image" Pattern Generator)
        self.tab_visual = tk.Frame(self.notebook, padx=8, pady=8)
        self.notebook.add(self.tab_visual, text="🎨 Visual Byte Matrix")

        vis_controls = tk.Frame(self.tab_visual)
        vis_controls.pack(fill="x", pady=(0, 6))

        tk.Label(vis_controls, text="Palette:").pack(side="left")
        pal_cb = ttk.Combobox(
            vis_controls,
            textvariable=self.color_mode_var,
            values=["Byte Value Heatmap", "UTF-8 Byte Role (ASCII / Lead / Continuation)", "Bit Density (Popcount)"],
            width=33,
            state="readonly",
        )
        pal_cb.pack(side="left", padx=6)
        pal_cb.bind("<<ComboboxSelected>>", lambda e: self._draw_byte_canvas())

        tk.Label(vis_controls, text="Size:").pack(side="left", padx=(6, 2))
        self.size_scale = tk.Scale(
            vis_controls,
            from_=14,
            to=46,
            orient="horizontal",
            variable=self.cell_size_var,
            command=lambda _: self._draw_byte_canvas(),
            length=85,
            showvalue=False,
            highlightthickness=0,
        )
        self.size_scale.pack(side="left")

        self.chk_hex = tk.Checkbutton(
            vis_controls,
            text="Hex",
            variable=self.show_hex_labels_var,
            command=self._draw_byte_canvas,
        )
        self.chk_hex.pack(side="left", padx=6)

        self.btn_export_img = tk.Button(
            vis_controls, text="🖼 Save PNG", command=self._export_canvas_image, relief="flat", padx=8, pady=2, font=("Segoe UI", 8)
        )
        self.btn_export_img.pack(side="right")

        self.legend_label = tk.Label(self.tab_visual, text="", font=("Segoe UI", 9), anchor="w")
        self.legend_label.pack(fill="x", pady=(0, 4))

        canvas_container = tk.Frame(self.tab_visual)
        canvas_container.pack(fill="both", expand=True)
        self.byte_canvas = tk.Canvas(canvas_container, highlightthickness=1)
        v_scroll = ttk.Scrollbar(canvas_container, orient="vertical", command=self.byte_canvas.yview)
        self.byte_canvas.configure(yscrollcommand=v_scroll.set)
        self.byte_canvas.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

        self.byte_canvas.bind("<Configure>", lambda e: self._draw_byte_canvas())
        self.byte_canvas.bind("<Motion>", self._on_canvas_hover)
        self.byte_canvas.bind("<Leave>", self._on_canvas_leave)
        self.byte_canvas.bind("<MouseWheel>", self._on_canvas_scroll)

        # Interactive Hover Inspector Bar
        self.hover_info_label = tk.Label(
            self.tab_visual,
            text="Hover over any byte tile above to inspect its exact offset, binary bits, and source character.",
            font=("Consolas", 9),
            anchor="w",
            pady=4,
            padx=6,
        )
        self.hover_info_label.pack(fill="x", pady=(6, 0))

        # TAB 2: Hex & Binary Inspector
        self.tab_hex = tk.Frame(self.notebook, padx=8, pady=8)
        self.notebook.add(self.tab_hex, text="🔢 Hex & Binary Streams")

        hex_opts = tk.Frame(self.tab_hex)
        hex_opts.pack(fill="x", pady=(0, 6))

        self.chk_upper = tk.Checkbutton(
            hex_opts, text="Uppercase Hex", variable=self.uppercase_hex_var, command=self.refresh_all
        )
        self.chk_upper.pack(side="left")

        tk.Label(hex_opts, text="Separator:").pack(side="left", padx=(12, 4))
        sep_cb = ttk.Combobox(
            hex_opts, textvariable=self.byte_sep_var, values=["Space", "\\x Prefix", "None", "Comma"], width=12, state="readonly"
        )
        sep_cb.pack(side="left")
        sep_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_all())

        self.btn_copy_hex = tk.Button(
            hex_opts, text="Copy Hex", command=self._copy_hex_stream, relief="flat", padx=8, pady=2, font=("Segoe UI", 8)
        )
        self.btn_copy_hex.pack(side="right")

        self.hex_text = tk.Text(self.tab_hex, font=("Consolas", 11), wrap="word", state="disabled", relief="flat", padx=8, pady=6)
        self.hex_text.pack(fill="both", expand=True)

        # TAB 3: Character-by-Character Breakdown
        self.tab_chars = tk.Frame(self.notebook, padx=8, pady=8)
        self.notebook.add(self.tab_chars, text="🔍 Per-Character Breakdown")

        filter_bar = tk.Frame(self.tab_chars)
        filter_bar.pack(fill="x", pady=(0, 6))
        tk.Label(filter_bar, text="Filter chars / codepoint / name:").pack(side="left")
        self.filter_entry = tk.Entry(filter_bar, textvariable=self.char_filter_var, font=("Consolas", 10), relief="flat")
        self.filter_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.filter_entry.bind("<KeyRelease>", lambda e: self._refresh_char_only())

        cols = ("char", "codepoint", "name", "encoded_hex", "byte_len")
        self.char_tree = ttk.Treeview(self.tab_chars, columns=cols, show="headings")
        self.char_tree.heading("char", text="Char")
        self.char_tree.heading("codepoint", text="Unicode")
        self.char_tree.heading("name", text="Official Unicode Name")
        self.char_tree.heading("encoded_hex", text="Encoded Bytes (Hex)")
        self.char_tree.heading("byte_len", text="Bytes")
        self.char_tree.column("char", width=55, anchor="center")
        self.char_tree.column("codepoint", width=85, anchor="center")
        self.char_tree.column("name", width=230)
        self.char_tree.column("encoded_hex", width=155)
        self.char_tree.column("byte_len", width=55, anchor="center")
        self.char_tree.pack(fill="both", expand=True)

        # TAB 4: All Encodings Showroom Matrix
        self.tab_compare = tk.Frame(self.notebook, padx=8, pady=8)
        self.notebook.add(self.tab_compare, text="📊 Compare All Encodings")

        tk.Label(
            self.tab_compare,
            text="Tip: Double-click any encoding row below to select it as your active 'Encode Text As' format.",
            font=("Segoe UI", 9, "italic"),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        comp_cols = ("encoding", "byte_count", "hex_preview", "roundtrip_status")
        self.comp_tree = ttk.Treeview(self.tab_compare, columns=comp_cols, show="headings")
        self.comp_tree.heading("encoding", text="Encoding Format")
        self.comp_tree.heading("byte_count", text="Total Bytes")
        self.comp_tree.heading("hex_preview", text="Byte Pattern Preview")
        self.comp_tree.heading("roundtrip_status", text="Can Encode Input Cleanly?")
        self.comp_tree.column("encoding", width=175)
        self.comp_tree.column("byte_count", width=85, anchor="center")
        self.comp_tree.column("hex_preview", width=230)
        self.comp_tree.column("roundtrip_status", width=155, anchor="center")
        self.comp_tree.pack(fill="both", expand=True)
        self.comp_tree.bind("<Double-1>", self._on_compare_double_click)

    def _apply_theme(self):
        t = THEMES[self.theme_var.get()]
        self.root.configure(bg=t["bg"])

        # Configure ttk widgets
        self.style.configure("TNotebook", background=t["bg"], borderwidth=0)
        self.style.configure("TNotebook.Tab", background=t["panel"], foreground=t["fg"], padding=[10, 4])
        self.style.map("TNotebook.Tab", background=[("selected", t["accent"])], foreground=[("selected", t["accent_fg"])])
        self.style.configure("Treeview", background=t["entry_bg"], foreground=t["entry_fg"], fieldbackground=t["entry_bg"], borderwidth=0)
        self.style.configure("Treeview.Heading", background=t["panel"], foreground=t["accent"], font=("Segoe UI", 9, "bold"))
        self.style.map("Treeview", background=[("selected", t["select"])], foreground=[("selected", t["fg"])])
        self.style.configure("TPanedwindow", background=t["border"])

        for frame in (self.top_bar, self.left_frame, self.right_frame, self.tab_visual, self.tab_hex, self.tab_chars, self.tab_compare):
            frame.configure(bg=t["bg"])

        self._recursive_theme_labels(self.root, t)

        for txt in (self.input_text, self.output_text, self.code_preview, self.hex_text):
            txt.configure(bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["accent"])

        self.filter_entry.configure(bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["accent"])
        self.byte_canvas.configure(bg=t["entry_bg"], highlightbackground=t["border"])
        self.hover_info_label.configure(bg=t["panel"], fg=t["accent"])
        self.size_scale.configure(bg=t["bg"], troughcolor=t["panel"], activebackground=t["accent"])

        for btn in (self.btn_open, self.btn_save, self.btn_copy, self.btn_clear, self.btn_swap, self.btn_export_img, self.btn_copy_hex):
            btn.configure(bg=t["panel"], fg=t["fg"], activebackground=t["select"], activeforeground=t["fg"])

        self.btn_fix.configure(bg=t["accent"], fg=t["accent_fg"], activebackground=t["accent"], activeforeground=t["accent_fg"])
        self._draw_byte_canvas()

    def _recursive_theme_labels(self, widget, t):
        for child in widget.winfo_children():
            parent_bg = t["panel"] if isinstance(widget, tk.LabelFrame) else t["bg"]
            if isinstance(child, tk.Label) and child is not self.hover_info_label:
                child.configure(bg=parent_bg, fg=t["fg"])
            elif isinstance(child, tk.Checkbutton):
                child.configure(bg=parent_bg, fg=t["fg"], selectcolor=t["entry_bg"], activebackground=parent_bg, activeforeground=t["fg"])
            elif isinstance(child, tk.LabelFrame):
                child.configure(bg=t["panel"], fg=t["accent"])
            elif isinstance(child, tk.Frame):
                child.configure(bg=parent_bg)
            self._recursive_theme_labels(child, t)

    def _load_preset(self):
        text = PRESETS[self.preset_var.get()]
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", text)
        self.refresh_all()

    def _clear_input(self):
        self.input_text.delete("1.0", "end")
        self.refresh_all()

    def _sync_encodings(self):
        self.dst_enc_var.set(self.src_enc_var.get())
        self.refresh_all()

    def _swap_encodings(self):
        s, d = self.src_enc_var.get(), self.dst_enc_var.get()
        self.src_enc_var.set(d)
        self.dst_enc_var.set(s)
        self.refresh_all()

    def _open_file(self):
        path = filedialog.askopenfilename(title="Select any text or binary file")
        if not path:
            return
        try:
            with open(path, "rb") as f:
                raw = f.read(4096)
            src_enc = clean_enc_name(self.src_enc_var.get())
            decoded = raw.decode(src_enc, errors="replace")
            self.input_text.delete("1.0", "end")
            self.input_text.insert("1.0", decoded)
            self.refresh_all()
        except Exception as exc:
            messagebox.showerror("File Error", str(exc))

    def _save_bytes(self):
        if not self.last_encoded_bytes:
            return
        path = filedialog.asksaveasfilename(title="Save Raw Encoded Bytes", defaultextension=".bin")
        if not path:
            return
        with open(path, "wb") as f:
            f.write(self.last_encoded_bytes)
        messagebox.showinfo("Saved", f"Saved {len(self.last_encoded_bytes)} raw bytes to:\n{path}")

    def _export_canvas_image(self):
        if not self.last_encoded_bytes:
            return
        path = filedialog.asksaveasfilename(
            title="Save Byte Pattern Matrix Image",
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("PPM Image", "*.ppm")],
        )
        if not path:
            return
        try:
            cell = max(self.cell_size_var.get(), 16)
            pad = 4
            cols = 16
            data = self.last_encoded_bytes
            rows = (len(data) + cols - 1) // cols
            w = pad + cols * (cell + pad)
            h = pad + rows * (cell + pad)

            bg_hex = THEMES[self.theme_var.get()]["entry_bg"]
            img = tk.PhotoImage(width=w, height=h)
            img.put(bg_hex, to=(0, 0, w, h))

            for idx, b in enumerate(data):
                r, c = divmod(idx, cols)
                x0 = pad + c * (cell + pad)
                y0 = pad + r * (cell + pad)
                fill, _ = self._byte_color(b)
                img.put(fill, to=(x0, y0, x0 + cell, y0 + cell))

            fmt = "ppm" if path.lower().endswith(".ppm") else "png"
            img.write(path, format=fmt)
            messagebox.showinfo("Exported", f"Saved {w}x{h} byte pattern matrix to:\n{path}")
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc))

    def _copy_snippet(self):
        code = self.code_preview.get("1.0", "end").strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(code)
        messagebox.showinfo("Copied", "Python snippet copied to clipboard!")

    def _copy_hex_stream(self):
        hex_str = self._format_bytes(self.last_encoded_bytes)
        self.root.clipboard_clear()
        self.root.clipboard_append(hex_str)
        messagebox.showinfo("Copied", "Formatted hex stream copied to clipboard!")

    def _on_compare_double_click(self, _event):
        sel = self.comp_tree.selection()
        if not sel:
            return
        enc_label = self.comp_tree.item(sel[0], "values")[0]
        if enc_label in ENCODINGS:
            self.src_enc_var.set(enc_label)
            self.refresh_all()

    def _refresh_char_only(self):
        raw_text = self.input_text.get("1.0", "end-1c")
        src_enc = clean_enc_name(self.src_enc_var.get())
        enc_err = self.encode_err_var.get()
        self._update_char_tree(raw_text, src_enc, enc_err)

    def refresh_all(self):
        raw_text = self.input_text.get("1.0", "end-1c")
        src_enc = clean_enc_name(self.src_enc_var.get())
        dst_enc = clean_enc_name(self.dst_enc_var.get())
        enc_err = self.encode_err_var.get()
        dec_err = self.decode_err_var.get()

        # 1. Encode
        try:
            encoded = raw_text.encode(src_enc, errors=enc_err)
            encode_status = "OK"
        except UnicodeEncodeError as e:
            encoded = b""
            encode_status = f"UnicodeEncodeError: {e.reason} at pos {e.start}"

        self.last_encoded_bytes = encoded

        # Build byte -> source character lookup map for interactive hover
        self.byte_to_char_map = []
        if encode_status == "OK":
            for idx, ch in enumerate(raw_text):
                ch_bytes = ch.encode(src_enc, errors=enc_err)
                for _ in ch_bytes:
                    self.byte_to_char_map.append((idx, ch))
            # Account for BOM prefix if present (e.g. utf-8-sig / utf-16 / utf-32)
            bom_len = len(encoded) - len(self.byte_to_char_map)
            if bom_len > 0:
                self.byte_to_char_map = [(-1, "<BOM>")] * bom_len + self.byte_to_char_map

        # 2. Decode
        if encode_status == "OK":
            try:
                decoded = encoded.decode(dst_enc, errors=dec_err)
                decode_status = "OK"
            except UnicodeDecodeError as e:
                decoded = ""
                decode_status = f"UnicodeDecodeError: {e.reason} at byte {e.start}"
        else:
            decoded = f"[{encode_status}]"
            decode_status = "Failed at encode step"

        # Update Decoded Output Box
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", decoded if decode_status == "OK" else f"[{decode_status}]")
        self.output_text.configure(state="disabled")

        # Update Stats
        ratio = (len(encoded) / len(raw_text)) if raw_text else 0.0
        self.stats_label.configure(
            text=(
                f"Characters (code points): {len(raw_text)}   |   "
                f"Encoded Size: {len(encoded)} bytes ({ratio:.2f} bytes/char)\n"
                f"Encode Status: {encode_status}   |   Decode Status: {decode_status}"
            )
        )

        # Update Python Code Snippet
        snippet = (
            f"text = {repr(raw_text)}\n"
            f'raw_bytes = text.encode("{src_enc}", errors="{enc_err}")  # {len(encoded)} bytes\n'
            f'result = raw_bytes.decode("{dst_enc}", errors="{dec_err}")'
        )
        self.code_preview.configure(state="normal")
        self.code_preview.delete("1.0", "end")
        self.code_preview.insert("1.0", snippet)
        self.code_preview.configure(state="disabled")

        # Update Tabs
        self._update_hex_tab(encoded)
        self._update_char_tree(raw_text, src_enc, enc_err)
        self._update_compare_tree(raw_text)
        self._draw_byte_canvas()

    def _format_bytes(self, data: bytes) -> str:
        fmt = "{:02X}" if self.uppercase_hex_var.get() else "{:02x}"
        sep_choice = self.byte_sep_var.get()
        if sep_choice == "\\x Prefix":
            return "".join(f"\\x{fmt.format(b)}" for b in data)
        sep = {"Space": " ", "None": "", "Comma": ", "}[sep_choice]
        return sep.join(fmt.format(b) for b in data)

    def _update_hex_tab(self, encoded: bytes):
        hex_str = self._format_bytes(encoded)
        bin_str = " ".join(f"{b:08b}" for b in encoded)
        dec_str = " ".join(str(b) for b in encoded)

        content = (
            f"=== HEXADECIMAL ({len(encoded)} bytes) ===\n{hex_str}\n\n"
            f"=== BINARY (8-bit octets) ===\n{bin_str}\n\n"
            f"=== DECIMAL BYTE VALUES (0–255) ===\n{dec_str}"
        )
        self.hex_text.configure(state="normal")
        self.hex_text.delete("1.0", "end")
        self.hex_text.insert("1.0", content)
        self.hex_text.configure(state="disabled")

    def _update_char_tree(self, text: str, src_enc: str, enc_err: str):
        for item in self.char_tree.get_children():
            self.char_tree.delete(item)

        query = self.char_filter_var.get().strip().lower()
        count = 0
        for ch in text:
            if count >= 300:
                break
            cp = f"U+{ord(ch):04X}"
            uname = get_unicode_name(ch)
            display_ch = repr(ch)[1:-1]

            if query and (query not in display_ch.lower() and query not in cp.lower() and query not in uname.lower()):
                continue

            try:
                b = ch.encode(src_enc, errors=enc_err)
                hex_b = " ".join(f"{x:02X}" for x in b)
                blen = len(b)
            except UnicodeEncodeError:
                hex_b = "UNSUPPORTED"
                blen = 0

            self.char_tree.insert("", "end", values=(display_ch, cp, uname, hex_b, blen))
            count += 1

    def _update_compare_tree(self, text: str):
        for item in self.comp_tree.get_children():
            self.comp_tree.delete(item)

        for label in ENCODINGS:
            enc = clean_enc_name(label)
            try:
                b = text.encode(enc, errors="strict")
                preview = " ".join(f"{x:02X}" for x in b[:16]) + (" ..." if len(b) > 16 else "")
                self.comp_tree.insert("", "end", values=(label, len(b), preview, "Yes (Lossless)"))
            except UnicodeEncodeError:
                b_rep = text.encode(enc, errors="replace")
                preview = " ".join(f"{x:02X}" for x in b_rep[:16]) + (" ..." if len(b_rep) > 16 else "")
                self.comp_tree.insert("", "end", values=(label, len(b_rep), preview, "No (Data Loss)"))

    def _byte_color(self, b: int) -> tuple[str, str]:
        mode = self.color_mode_var.get()
        if mode.startswith("UTF-8"):
            if b < 0x80:
                return "#22c55e", "#052e16"  # Green: ASCII 0xxxxxxx
            elif 0x80 <= b <= 0xBF:
                return "#3b82f6", "#ffffff"  # Blue: Continuation 10xxxxxx
            elif 0xC2 <= b <= 0xF4:
                return "#f59e0b", "#1c1917"  # Amber: Multi-byte Lead
            else:
                return "#ef4444", "#ffffff"  # Red: Invalid UTF-8 byte
        elif mode.startswith("Bit"):
            ones = bin(b).count("1")
            shades = ["#1e293b", "#1e3a8a", "#1d4ed8", "#0284c7", "#0d9488", "#16a34a", "#ca8a04", "#ea580c", "#dc2626"]
            fg = "#ffffff" if ones != 5 else "#000000"
            return shades[ones], fg
        else:  # Byte Value Heatmap
            r = b
            g = 255 - abs(b - 128) * 2
            bl = 255 - b
            fg = "#000000" if (r * 0.299 + g * 0.587 + bl * 0.114) > 140 else "#ffffff"
            return f"#{r:02x}{g:02x}{bl:02x}", fg

    def _draw_byte_canvas(self):
        self.byte_canvas.delete("all")
        self.tile_rects.clear()
        self.hovered_tile = None

        data = self.last_encoded_bytes
        mode = self.color_mode_var.get()

        if mode.startswith("UTF-8"):
            self.legend_label.configure(
                text="Legend:  [Green] 0x00–0x7F ASCII   |   [Amber] 0xC2–0xF4 Lead   |   [Blue] 0x80–0xBF Continuation   |   [Red] Invalid"
            )
        elif mode.startswith("Bit"):
            self.legend_label.configure(
                text="Legend:  Color reflects number of '1' bits in each byte (0 bits = Dark Slate → 8 bits = Bright Red)"
            )
        else:
            self.legend_label.configure(
                text="Legend:  Visual fingerprint of raw byte values (0x00 = Cool Blue → 0x80 = Green → 0xFF = Warm Red)"
            )

        if not data:
            return

        width = max(self.byte_canvas.winfo_width(), 300)
        cell = self.cell_size_var.get()
        pad = 3
        step = cell + pad
        cols = max(1, (width - pad) // step)

        for idx, b in enumerate(data):
            r, c = divmod(idx, cols)
            x0 = pad + c * step
            y0 = pad + r * step
            x1 = x0 + cell
            y1 = y0 + cell
            fill, fg = self._byte_color(b)

            rect_id = self.byte_canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline="", width=2)
            self.tile_rects[idx] = rect_id

            if self.show_hex_labels_var.get() and cell >= 18:
                font_size = max(7, cell // 3)
                self.byte_canvas.create_text(
                    (x0 + x1) / 2,
                    (y0 + y1) / 2,
                    text=f"{b:02X}",
                    fill=fg,
                    font=("Consolas", font_size, "bold"),
                )

        total_rows = (len(data) + cols - 1) // cols
        self.byte_canvas.configure(scrollregion=(0, 0, width, pad + total_rows * step))

    def _on_canvas_scroll(self, event):
        self.byte_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_canvas_hover(self, event):
        if not self.last_encoded_bytes:
            return
        cx = self.byte_canvas.canvasx(event.x)
        cy = self.byte_canvas.canvasy(event.y)

        width = max(self.byte_canvas.winfo_width(), 300)
        cell = self.cell_size_var.get()
        pad = 3
        step = cell + pad
        cols = max(1, (width - pad) // step)

        col = int((cx - pad) // step)
        row = int((cy - pad) // step)
        if col < 0 or col >= cols or row < 0:
            self._on_canvas_leave(None)
            return

        idx = row * cols + col
        if idx < 0 or idx >= len(self.last_encoded_bytes):
            self._on_canvas_leave(None)
            return

        if self.hovered_tile != idx:
            if self.hovered_tile is not None and self.hovered_tile in self.tile_rects:
                self.byte_canvas.itemconfigure(self.tile_rects[self.hovered_tile], outline="")
            self.hovered_tile = idx
            accent = THEMES[self.theme_var.get()]["accent"]
            self.byte_canvas.itemconfigure(self.tile_rects[idx], outline=accent)

        b = self.last_encoded_bytes[idx]
        char_info = ""
        if idx < len(self.byte_to_char_map):
            c_idx, ch = self.byte_to_char_map[idx]
            if c_idx == -1:
                char_info = "Source: Byte Order Mark (BOM)"
            else:
                char_info = f"Char[{c_idx}]: {repr(ch)} (U+{ord(ch):04X})"

        self.hover_info_label.configure(
            text=f"Byte[{idx}]  |  Hex: 0x{b:02X}  |  Dec: {b:3d}  |  Bin: 0b{b:08b}  |  {char_info}"
        )

    def _on_canvas_leave(self, _event):
        if self.hovered_tile is not None and self.hovered_tile in self.tile_rects:
            self.byte_canvas.itemconfigure(self.tile_rects[self.hovered_tile], outline="")
        self.hovered_tile = None
        self.hover_info_label.configure(
            text="Hover over any byte tile above to inspect its exact offset, binary bits, and source character."
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = EncodingShowroomApp(root)
    root.mainloop()
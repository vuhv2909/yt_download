from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from main import DownloadConfig, DownloadError, QUALITY_CHOICES, download_audio


class QueueLogger:
    def __init__(self, messages: queue.Queue[tuple[str, str]]) -> None:
        self.messages = messages

    def debug(self, message: str) -> None:
        if message.startswith("[debug]"):
            return
        self.messages.put(("log", message))

    def warning(self, message: str) -> None:
        self.messages.put(("log", f"WARNING: {message}"))

    def error(self, message: str) -> None:
        self.messages.put(("log", f"ERROR: {message}"))


class DownloadApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("YouTube Download Music")
        self.geometry("760x560")
        self.minsize(680, 500)

        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()
        self.worker: threading.Thread | None = None

        self.url_var = tk.StringVar()
        self.output_var = tk.StringVar(value=str(Path("downloads").resolve()))
        self.quality_var = tk.StringVar(value="320")
        self.limit_var = tk.StringVar()
        self.archive_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="San sang")
        self.progress_var = tk.DoubleVar(value=0)

        self._build_ui()
        self.after(100, self._poll_messages)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(7, weight=1)

        ttk.Label(root, text="YouTube URL").grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        url_entry = ttk.Entry(root, textvariable=self.url_var)
        url_entry.grid(row=0, column=1, columnspan=2, sticky=tk.EW, pady=(0, 8))
        url_entry.focus_set()

        ttk.Label(root, text="Thu muc luu").grid(row=1, column=0, sticky=tk.W, pady=(0, 8))
        ttk.Entry(root, textvariable=self.output_var).grid(row=1, column=1, sticky=tk.EW, pady=(0, 8))
        ttk.Button(root, text="Chon...", command=self._choose_output).grid(
            row=1, column=2, sticky=tk.EW, padx=(8, 0), pady=(0, 8)
        )

        ttk.Label(root, text="Chat luong").grid(row=2, column=0, sticky=tk.W, pady=(0, 8))
        quality_box = ttk.Combobox(
            root,
            textvariable=self.quality_var,
            values=[f"{value} kbps" for value in QUALITY_CHOICES],
            state="readonly",
            width=12,
        )
        quality_box.current(len(QUALITY_CHOICES) - 1)
        quality_box.grid(row=2, column=1, sticky=tk.W, pady=(0, 8))

        ttk.Label(root, text="Gioi han").grid(row=3, column=0, sticky=tk.W, pady=(0, 8))
        limit_frame = ttk.Frame(root)
        limit_frame.grid(row=3, column=1, sticky=tk.W, pady=(0, 8))
        ttk.Entry(limit_frame, textvariable=self.limit_var, width=12).pack(side=tk.LEFT)
        ttk.Label(limit_frame, text="video, de trong neu tai het").pack(side=tk.LEFT, padx=(8, 0))

        ttk.Checkbutton(
            root,
            text="Dung download_archive.txt de bo qua video da tai",
            variable=self.archive_var,
        ).grid(row=4, column=1, columnspan=2, sticky=tk.W, pady=(0, 12))

        actions = ttk.Frame(root)
        actions.grid(row=5, column=0, columnspan=3, sticky=tk.EW, pady=(0, 12))
        actions.columnconfigure(0, weight=1)
        self.start_button = ttk.Button(actions, text="Bat dau tai", command=self._start_download)
        self.start_button.grid(row=0, column=0, sticky=tk.W)
        ttk.Button(actions, text="Mo thu muc", command=self._open_output).grid(
            row=0, column=1, sticky=tk.E, padx=(8, 0)
        )

        self.progress = ttk.Progressbar(root, variable=self.progress_var, maximum=100)
        self.progress.grid(row=6, column=0, columnspan=3, sticky=tk.EW, pady=(0, 8))

        log_frame = ttk.LabelFrame(root, text="Log")
        log_frame.grid(row=7, column=0, columnspan=3, sticky=tk.NSEW)
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_text = tk.Text(log_frame, height=14, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky=tk.NSEW)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky=tk.NS)
        self.log_text.configure(yscrollcommand=scrollbar.set)

        ttk.Label(root, textvariable=self.status_var).grid(
            row=8, column=0, columnspan=3, sticky=tk.W, pady=(8, 0)
        )

    def _choose_output(self) -> None:
        directory = filedialog.askdirectory(initialdir=self.output_var.get() or os.getcwd())
        if directory:
            self.output_var.set(directory)

    def _open_output(self) -> None:
        path = Path(self.output_var.get()).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path.resolve())

    def _start_download(self) -> None:
        if self.worker and self.worker.is_alive():
            return

        try:
            config = self._read_config()
        except ValueError as exc:
            messagebox.showerror("Khong hop le", str(exc))
            return

        self._clear_log()
        self._append_log("Bat dau tai...\n")
        self.status_var.set("Dang tai")
        self.progress_var.set(0)
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self.start_button.configure(state=tk.DISABLED)

        self.worker = threading.Thread(target=self._download_worker, args=(config,), daemon=True)
        self.worker.start()

    def _read_config(self) -> DownloadConfig:
        url = self.url_var.get().strip()
        if not url:
            raise ValueError("Nhap link YouTube truoc khi tai.")

        limit_text = self.limit_var.get().strip()
        limit = None
        if limit_text:
            try:
                limit = int(limit_text)
            except ValueError as exc:
                raise ValueError("Gioi han phai la so nguyen duong.") from exc
            if limit < 1:
                raise ValueError("Gioi han phai la so nguyen duong.")

        quality = self.quality_var.get().split()[0]
        return DownloadConfig(
            url=url,
            output=self.output_var.get().strip() or "downloads",
            quality=quality,
            limit=limit,
            no_archive=not self.archive_var.get(),
            logger=QueueLogger(self.messages),
            progress_hooks=[self._progress_hook],
        )

    def _download_worker(self, config: DownloadConfig) -> None:
        try:
            error_count = download_audio(config)
        except ValueError as exc:
            self.messages.put(("failed", f"URL khong hop le: {exc}"))
        except RuntimeError as exc:
            self.messages.put(("failed", str(exc)))
        except DownloadError as exc:
            self.messages.put(("failed", f"Tai that bai: {exc}"))
        except Exception as exc:  # pragma: no cover - last line of defense for UI stability
            self.messages.put(("failed", f"Loi khong mong muon: {exc}"))
        else:
            if error_count:
                self.messages.put(("failed", f"Hoan tat voi {error_count} loi."))
            else:
                self.messages.put(("done", "Tai xong."))

    def _progress_hook(self, data: dict) -> None:
        status = data.get("status")
        if status == "downloading":
            downloaded = data.get("downloaded_bytes") or 0
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            filename = Path(data.get("filename") or "").name
            if total:
                percent = min(downloaded / total * 100, 100)
                self.messages.put(("progress", percent))
                self.messages.put(("status", f"Dang tai {percent:.1f}% - {filename}"))
            else:
                self.messages.put(("status", f"Dang tai - {filename}"))
        elif status == "finished":
            filename = Path(data.get("filename") or "").name
            self.messages.put(("progress", 100))
            self.messages.put(("log", f"Da tai xong, dang convert MP3: {filename}"))

    def _poll_messages(self) -> None:
        while True:
            try:
                kind, payload = self.messages.get_nowait()
            except queue.Empty:
                break

            if kind == "log":
                self._append_log(f"{payload}\n")
            elif kind == "status":
                self.status_var.set(str(payload))
            elif kind == "progress":
                self._set_progress(float(payload))
            elif kind == "done":
                self._finish(str(payload), success=True)
            elif kind == "failed":
                self._finish(str(payload), success=False)

        self.after(100, self._poll_messages)

    def _set_progress(self, value: float) -> None:
        if str(self.progress.cget("mode")) != "determinate":
            self.progress.stop()
            self.progress.configure(mode="determinate")
        self.progress_var.set(value)

    def _finish(self, message: str, success: bool) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress_var.set(100 if success else 0)
        self.start_button.configure(state=tk.NORMAL)
        self.status_var.set(message)
        self._append_log(f"{message}\n")
        if success:
            messagebox.showinfo("Hoan tat", message)
        else:
            messagebox.showerror("Loi", message)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, message)
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _clear_log(self) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state=tk.DISABLED)


if __name__ == "__main__":
    DownloadApp().mainloop()

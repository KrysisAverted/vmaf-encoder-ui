"""
VMAF Encoder UI
================

This script provides a simple graphical user interface for encoding a single
reference video into multiple encodes with progressively lower quality and
evaluating their perceptual quality using the Video Multi‑Method Assessment
Fusion (VMAF) metric.  The goal is to reduce the VMAF score by roughly five
points for each new encode by adjusting the encoder settings (e.g. the CRF
value when using the x264 encoder).  The user chooses a source video via
the UI, triggers the encode process, and then generates the VMAF scores
for the resulting files.  Results are displayed in a pop‑up window.

**Note:** This application relies on external programs (ffmpeg compiled
with libvmaf) to perform the encodes and quality evaluation.  Those
dependencies must be installed on the system for the application to work
properly.  See the accompanying README for more information.
"""

import json
import os
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import List, Tuple


class VmafApp:
    """Main application class providing the GUI and encoding logic."""

    def __init__(self) -> None:
        self.window = tk.Tk()
        self.window.title("VMAF Encoder")
        self.window.geometry("500x200")

        # Video selection
        self.video_path_var = tk.StringVar()
        self._build_widgets()

        # List to store paths of encoded files
        self.encoded_files: List[Tuple[str, int]] = []  # (path, crf)

    def _build_widgets(self) -> None:
        """Create UI widgets."""
        padding = {"padx": 8, "pady": 4}

        # Label and entry for the source video
        tk.Label(self.window, text="Source video:").grid(row=0, column=0, sticky="w", **padding)
        self.entry = tk.Entry(self.window, textvariable=self.video_path_var, width=40)
        self.entry.grid(row=0, column=1, sticky="we", **padding)
        tk.Button(self.window, text="Browse…", command=self.browse_video).grid(row=0, column=2, **padding)

        # Encode button
        tk.Button(self.window, text="Encode Videos", command=self.encode_videos).grid(row=1, column=0, columnspan=3, **padding)

        # Generate VMAF results button
        tk.Button(self.window, text="Generate VMAF Results", command=self.generate_vmaf_results).grid(
            row=2, column=0, columnspan=3, **padding
        )

        # Status label
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(self.window, textvariable=self.status_var).grid(row=3, column=0, columnspan=3, sticky="w", **padding)

    def browse_video(self) -> None:
        """Prompt the user to select a video file."""
        filepath = filedialog.askopenfilename(
            title="Select video file",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")],
        )
        if filepath:
            self.video_path_var.set(filepath)

    def encode_videos(self) -> None:
        """Encode the source video using a range of CRF values to produce lower quality versions."""
        input_path = self.video_path_var.get()
        if not input_path:
            messagebox.showerror("Error", "Please select a source video first.")
            return

        # Clear any previous encodes
        self.encoded_files.clear()

        # Base directory for outputs
        output_dir = os.path.join(os.path.dirname(input_path), "encoded")
        os.makedirs(output_dir, exist_ok=True)

        # Use a series of CRF values to create progressively lower quality videos.
        crf_values = [18, 24, 30, 36]  # adjust as needed for ~5 VMAF drop per step
        self.status_var.set("Encoding videos…")
        self.window.update_idletasks()

        for crf in crf_values:
            output_path = os.path.join(
                output_dir, f"{os.path.splitext(os.path.basename(input_path))[0]}_crf{crf}.mp4"
            )
            cmd = [
                "ffmpeg",
                "-y",  # overwrite without asking
                "-i", input_path,
                "-c:v", "libx264",
                "-crf", str(crf),
                "-preset", "medium",
                "-c:a", "copy",
                output_path,
            ]
            try:
                subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.encoded_files.append((output_path, crf))
            except subprocess.CalledProcessError as e:
                messagebox.showerror(
                    "Encoding error",
                    f"Failed to encode with CRF {crf}.\nCommand: {' '.join(cmd)}\nError: {e.stderr.decode(errors='ignore')}",
                )
                return

        self.status_var.set(f"Finished encoding {len(self.encoded_files)} files in '{output_dir}'.")

    def _run_vmaf(self, ref_path: str, dist_path: str) -> float:
        """Compute the VMAF score between the reference and distorted video using ffmpeg."""
        # Output VMAF to JSON for easier parsing. Use built‑in vmaf model path if available.
        vmaf_log = os.path.join(os.path.dirname(dist_path), "vmaf_temp.json")
        # Remove old log if present
        try:
            os.remove(vmaf_log)
        except FileNotFoundError:
            pass

        cmd = [
            "ffmpeg",
            "-i",
            dist_path,
            "-i",
            ref_path,
            "-lavfi",
            f"libvmaf=model_path=/usr/share/model/vmaf_v0.6.1.pkl:log_fmt=json:log_path={vmaf_log}",
            "-f",
            "null",
            "-",
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"VMAF calculation failed for {dist_path}: {e.stderr.decode(errors='ignore')}")

        # Parse JSON result
        try:
            with open(vmaf_log, "r", encoding="utf-8") as f:
                data = json.load(f)
            # The top‑level dict contains an array of frame metrics; global_mean is the overall VMAF
            score = float(data.get("pooled_metrics", {}).get("vmaf", {}).get("mean", 0.0))
        except Exception as e:
            raise RuntimeError(f"Failed to parse VMAF log for {dist_path}: {e}")
        finally:
            # Clean up log
            try:
                os.remove(vmaf_log)
            except FileNotFoundError:
                pass
        return score

    def generate_vmaf_results(self) -> None:
        """Evaluate each encoded file against the original and display VMAF results."""
        if not self.encoded_files:
            messagebox.showerror("Error", "No encoded files found. Please run 'Encode Videos' first.")
            return

        ref_path = self.video_path_var.get()
        if not ref_path:
            messagebox.showerror("Error", "Source video path missing.")
            return

        results = []
        self.status_var.set("Computing VMAF scores…")
        self.window.update_idletasks()

        for path, crf in self.encoded_files:
            try:
                score = self._run_vmaf(ref_path, path)
                results.append((crf, path, score))
            except RuntimeError as e:
                messagebox.showerror("VMAF error", str(e))
                return

        # Sort by CRF for display
        results.sort(key=lambda x: x[0])

        # Build message
        lines = ["VMAF Results:"]
        for crf, path, score in results:
            filename = os.path.basename(path)
            lines.append(f"CRF {crf}: {filename} => VMAF {score:.2f}")
        msg = "\n".join(lines)

        self.status_var.set("Finished computing VMAF scores.")
        messagebox.showinfo("VMAF Scores", msg)

    def run(self) -> None:
        """Run the Tkinter event loop."""
        self.window.mainloop()


if __name__ == "__main__":
    app = VmafApp()
    app.run()
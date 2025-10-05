# VMAF Encoder UI

This repository contains a simple Python application that helps you generate
multiple encodes of a single video and evaluate their perceptual quality
using Netflix’s Video Multi‑Method Assessment Fusion (VMAF) metric.  The
graphical interface allows you to select a source video, automatically
encode it at progressively lower quality settings and then compute the
VMAF score for each of the encoded files.

## Features

- **User‑friendly GUI:** Built with Tkinter, the application provides
  buttons to choose the source video, start the encoding process, and
  generate VMAF results.
- **Automatic encoding:** Encodes the selected video multiple times using
  different Constant Rate Factor (CRF) values via the `ffmpeg` command
  line.  Each CRF value produces a file with lower quality (and lower
  expected VMAF score).
- **VMAF evaluation:** Uses `ffmpeg` compiled with `libvmaf` to compute the
  VMAF score of each encoded file against the original.  Results are
  displayed in a pop‑up window.
- **Meaningful filenames:** Output files are named based on the source
  file name and the CRF value used (e.g. `input_crf24.mp4`).

## Prerequisites

Before running the application you will need:

1. **Python 3.8+** – The application uses standard library modules only.
2. **FFmpeg built with libvmaf support** – Both encoding and VMAF
   calculation are performed via `ffmpeg`.  You can verify that your
   ffmpeg build supports `libvmaf` by running:

   ```bash
   ffmpeg -hide_banner -filters | grep vmaf
   ```

   If nothing is returned, you may need to build ffmpeg with
   `--enable-libvmaf` or install a package that includes it (e.g. via
   `brew install ffmpeg --with-libvmaf` on macOS or `apt install
   libvmaf-dev` on some Linux distributions).

3. **VMAF models** – The script uses a default VMAF model path of
   `/usr/share/model/vmaf_v0.6.1.pkl`.  Adjust this path in
   `app.py` if your model is installed elsewhere.  The official models are
   included with the open‑source [vmaf project](https://github.com/Netflix/vmaf).

## Usage

1. Clone this repository and change into the directory:

   ```bash
   git clone https://github.com/yourusername/vmaf-encoder-ui.git
   cd vmaf-encoder-ui
   ```

2. Run the application:

   ```bash
   python3 app.py
   ```

3. In the UI, click **Browse…** to select your source video (e.g.
   `input.mp4`).  Then click **Encode Videos**.  The application will
   produce several new files in a subdirectory called `encoded/` next to
   your original video.  Their names include the CRF value used.

4. After encoding completes, click **Generate VMAF Results**.  The tool
   will compute the VMAF score for each encoded file relative to the
   original and display the results.  Lower scores indicate lower
   perceived quality.

## How encoding settings affect VMAF

The Constant Rate Factor (CRF) value in the x264 encoder determines the
overall quality and bitrate of the output.  Lower CRF values yield higher
quality (and higher VMAF) at the cost of larger file sizes.  Higher CRF
values decrease quality and reduce the VMAF score.  In this example,
CRF values of 18, 24, 30 and 36 are used, which should roughly decrease
VMAF by about five points per step on typical content.  Feel free to
adjust the `crf_values` list in `app.py` to suit your own quality/size
trade‑offs.

## License

This project is released under the MIT License.  See `LICENSE` for
details.
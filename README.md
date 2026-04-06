# blurbg

`blurbg` is a small Python CLI that uses BRIA RMBG-2.0 locally to isolate the person in a JPEG, keeps that subject sharp, and applies a light blur to the background before writing a final JPEG.

## Setup

```bash
uv sync --cache-dir .uv-cache
```

The CLI automatically loads environment variables from `.env` in the project root.

## Model Setup

You need access to RMBG-2.0 in one of these ways.

Use a local model checkout:

```bash
RMBG2_MODEL_PATH=/absolute/path/to/RMBG-2.0
```

Or use Hugging Face access:

```bash
export HF_TOKEN=your_huggingface_token
```

Example `.env`:

```bash
RMBG2_MODEL_PATH=/Users/taimoor/Coding/RMBG-2.0
```

## Usage

```bash
uv run --cache-dir .uv-cache blurbg input.jpg output.jpg
```

Optional tuning:

```bash
uv run --cache-dir .uv-cache blurbg input.jpg output.jpg --blur-radius 3 --threshold 0.55 --edge-softness 3
```

## Parameters

- `input.jpg`: source JPEG image.
- `output.jpg`: destination JPEG image.
- `--blur-radius`: background blur strength. Default `3.0`.
- `--threshold`: foreground mask cutoff from `0.0` to `1.0`. Higher values make the subject selection tighter. Default `0.55`.
- `--edge-softness`: softens the mask edge to avoid harsh cut lines. Default `3.0`.

## Behavior

- JPEG is the only supported input and output format.
- The tool always uses BRIA RMBG-2.0 for subject selection.
- If `RMBG2_MODEL_PATH` is set, the CLI loads the local model code and weights directly from that directory.
- If `RMBG2_MODEL_PATH` is not set, the CLI falls back to `briaai/RMBG-2.0`, which requires Hugging Face access.

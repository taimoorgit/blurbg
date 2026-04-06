# blurbg

`blurbg` is a small Python CLI that uses BRIA RMBG-2.0 locally to isolate the person in a JPEG, keeps that subject sharp, and applies a light blur to the background before writing a final JPEG.

## Setup

```bash
uv sync --cache-dir .uv-cache
```

The CLI automatically loads environment variables from `.env` in the project root.

## Model Setup

You need the RMBG-2.0 model repo available locally.

Start from [`.env.example`](/Users/taimoor/Coding/blurbg/.env.example) and create `.env` with your local model path.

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
uv run --cache-dir .uv-cache blurbg input.jpg output.jpg \
    --blur-radius 3 \
    --threshold 0.55 \
    --edge-softness 3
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
- Generated test outputs can be written into [`outputs/`](/Users/taimoor/Coding/blurbg/outputs), which is kept in the repo with [`.keep`](/Users/taimoor/Coding/blurbg/outputs/.keep).

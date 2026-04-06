from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageFilter

_RUNTIME_CACHE_DIR = Path(tempfile.gettempdir()) / "blurbg-runtime-cache"
_RUNTIME_CACHE_DIR.mkdir(parents=True, exist_ok=True)
(_RUNTIME_CACHE_DIR / "matplotlib").mkdir(parents=True, exist_ok=True)
(_RUNTIME_CACHE_DIR / "xdg").mkdir(parents=True, exist_ok=True)
(_RUNTIME_CACHE_DIR / "huggingface").mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_RUNTIME_CACHE_DIR / "matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(_RUNTIME_CACHE_DIR / "xdg"))
os.environ.setdefault("HF_HOME", str(_RUNTIME_CACHE_DIR / "huggingface"))
os.environ.setdefault("TRANSFORMERS_CACHE", str(_RUNTIME_CACHE_DIR / "huggingface" / "transformers"))

RMBG2_MODEL_ID = "briaai/RMBG-2.0"


@dataclass(slots=True)
class ProcessResult:
    output: Image.Image
    mask: Image.Image
    subject: Image.Image


def is_jpeg_path(path: str | Path) -> bool:
    return Path(path).suffix.lower() in {".jpg", ".jpeg"}


@lru_cache(maxsize=1)
def _load_rmbg2_model() -> tuple[object, object, str]:
    try:
        import torch
        from safetensors.torch import load_file as load_safetensors_file
        from transformers.dynamic_module_utils import get_class_from_dynamic_module
        from transformers import AutoModelForImageSegmentation
    except ImportError as exc:
        raise RuntimeError(
            "RMBG-2.0 dependencies are not installed. Run `uv sync --cache-dir .uv-cache` first."
        ) from exc

    if torch.backends.mps.is_available():
        device = "mps"
    else:
        device = "cpu"

    model_source = os.environ.get("RMBG2_MODEL_PATH", RMBG2_MODEL_ID)
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    model_source_path = Path(model_source)

    try:
        if model_source_path.exists() and model_source_path.is_dir():
            config_class = get_class_from_dynamic_module(
                "BiRefNet_config.BiRefNetConfig",
                str(model_source_path),
            )
            model_class = get_class_from_dynamic_module(
                "birefnet.BiRefNet",
                str(model_source_path),
            )
            config = config_class.from_pretrained(str(model_source_path))
            model = model_class(config=config)

            safetensors_path = model_source_path / "model.safetensors"
            if safetensors_path.exists():
                state_dict = load_safetensors_file(str(safetensors_path))
            else:
                pytorch_bin_path = model_source_path / "pytorch_model.bin"
                if not pytorch_bin_path.exists():
                    raise RuntimeError(
                        f"Could not find model weights in {model_source_path}. "
                        "Expected model.safetensors or pytorch_model.bin."
                    )
                state_dict = torch.load(str(pytorch_bin_path), map_location="cpu")

            missing, unexpected = model.load_state_dict(state_dict, strict=False)
            if missing or unexpected:
                raise RuntimeError(
                    "RMBG-2.0 weights did not load cleanly. "
                    f"Missing keys: {len(missing)}, unexpected keys: {len(unexpected)}."
                )

            model = model.eval().to(device)
        else:
            model = AutoModelForImageSegmentation.from_pretrained(
                model_source,
                trust_remote_code=True,
                low_cpu_mem_usage=False,
                token=token,
            ).eval().to(device)
    except OSError as exc:
        if model_source == RMBG2_MODEL_ID:
            raise RuntimeError(
                "RMBG-2.0 is configured, but the model weights are gated. "
                "Accept access for briaai/RMBG-2.0 on Hugging Face and set HF_TOKEN, "
                "or set RMBG2_MODEL_PATH to a local model directory."
            ) from exc
        raise RuntimeError(
            f"Unable to load RMBG-2.0 from {model_source}. "
            "Set RMBG2_MODEL_PATH to a valid local model directory."
        ) from exc

    return torch, model, device


def _mask_array_to_image(mask: np.ndarray, threshold: float, edge_softness: float) -> Image.Image:
    mask = np.clip((mask - threshold) / max(1e-6, 1.0 - threshold), 0.0, 1.0)
    mask_image = Image.fromarray((mask * 255).astype(np.uint8), mode="L")

    if edge_softness > 0:
        mask_image = mask_image.filter(ImageFilter.GaussianBlur(radius=edge_softness))

    return mask_image


def _build_mask_rmbg2(
    image: Image.Image,
    threshold: float,
    edge_softness: float,
) -> Image.Image:
    torch, model, device = _load_rmbg2_model()

    from torchvision import transforms

    rgb_image = image.convert("RGB")
    transform_image = transforms.Compose(
        [
            transforms.Resize((1024, 1024)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )

    input_images = transform_image(rgb_image).unsqueeze(0).to(device)

    with torch.no_grad():
        preds = model(input_images)[-1].sigmoid().cpu()

    mask_tensor = preds[0].squeeze().clamp(0.0, 1.0)
    mask_array = mask_tensor.numpy().astype(np.float32)
    mask_image = Image.fromarray((mask_array * 255).astype(np.uint8), mode="L")
    mask_image = mask_image.resize(rgb_image.size, Image.Resampling.LANCZOS)
    mask_array = np.asarray(mask_image, dtype=np.float32) / 255.0

    return _mask_array_to_image(mask_array, threshold=threshold, edge_softness=edge_softness)


def blur_background(
    input_path: str | Path,
    *,
    blur_radius: float = 3.0,
    threshold: float = 0.55,
    edge_softness: float = 3.0,
) -> ProcessResult:
    if not is_jpeg_path(input_path):
        raise ValueError("Input image must be a JPEG file with a .jpg or .jpeg extension.")

    image = Image.open(input_path).convert("RGBA")
    mask = _build_mask_rmbg2(
        image,
        threshold=threshold,
        edge_softness=edge_softness,
    )

    subject = Image.composite(image, Image.new("RGBA", image.size, (0, 0, 0, 0)), mask)
    blurred_background = image.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    output = Image.composite(image, blurred_background, mask)
    return ProcessResult(output=output, mask=mask, subject=subject)

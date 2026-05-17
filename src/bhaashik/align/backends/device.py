"""Device validation helpers for neural alignment backends."""

from __future__ import annotations

from typing import Any


def assert_torch_device_usable(torch_module: Any, device: Any) -> None:
    """Fail early when the selected CUDA device cannot run this PyTorch build."""
    if device.type != "cuda":
        return

    try:
        probe = torch_module.ones(1, device=device)
        _ = probe != 0
        torch_module.cuda.synchronize(device)
    except Exception as exc:
        device_index = (
            device.index
            if device.index is not None
            else torch_module.cuda.current_device()
        )
        try:
            device_name = torch_module.cuda.get_device_name(device_index)
            capability = ".".join(
                map(str, torch_module.cuda.get_device_capability(device_index))
            )
        except Exception:
            device_name = "unknown"
            capability = "unknown"
        supported_arches = ", ".join(torch_module.cuda.get_arch_list()) or "unknown"
        cuda_version = getattr(torch_module.version, "cuda", None) or "unknown"
        raise RuntimeError(
            "Selected CUDA device is not usable by this PyTorch build. "
            "This often means the installed PyTorch/CUDA wheel was not compiled "
            "for the GPU compute capability. "
            f"device={device}, gpu={device_name}, capability={capability}, "
            f"torch_cuda={cuda_version}, torch_arches={supported_arches}. "
            "Install a PyTorch/CUDA build compatible with this GPU, or rerun "
            "with --device cpu."
        ) from exc

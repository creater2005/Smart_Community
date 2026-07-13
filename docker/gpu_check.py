#!/usr/bin/env python3
import os
import shutil
import subprocess
import sys


def section(title):
    print(f"\n== {title} ==")


def run(command):
    if shutil.which(command[0]) is None:
        print(f"{command[0]} not found")
        return False
    completed = subprocess.run(command, text=True, capture_output=True, check=False)
    output = (completed.stdout or completed.stderr).strip()
    if output:
        print(output)
    return completed.returncode == 0


def main():
    failed = False

    section("NVIDIA runtime")
    if not run(["nvidia-smi"]):
        print("nvidia-smi failed. Start the container with --gpus all.")
        failed = True

    section("PyTorch / YOLO CUDA")
    try:
        import torch
        from ultralytics import YOLO  # noqa: F401

        print(f"torch: {torch.__version__}")
        print(f"torch cuda available: {torch.cuda.is_available()}")
        print(f"torch cuda version: {torch.version.cuda}")
        if torch.cuda.is_available():
            print(f"torch gpu count: {torch.cuda.device_count()}")
            print(f"torch gpu 0: {torch.cuda.get_device_name(0)}")
        else:
            failed = True
    except Exception as exc:
        print(f"torch/ultralytics import failed: {exc}")
        failed = True

    section("PaddlePaddle / PaddleOCR CUDA")
    try:
        import paddle

        compiled = bool(paddle.device.is_compiled_with_cuda())
        cuda_attr = getattr(paddle.version, "cuda", None)
        cuda_version = cuda_attr() if callable(cuda_attr) else cuda_attr
        print(f"paddle: {paddle.__version__}")
        print(f"paddle compiled with cuda: {compiled}")
        print(f"paddle cuda version: {cuda_version or 'unknown'}")
        try:
            print(f"paddle gpu count: {paddle.device.cuda.device_count()}")
        except Exception as exc:
            print(f"paddle gpu count unavailable: {exc}")
        if not compiled:
            failed = True
    except Exception as exc:
        print(f"paddle import failed: {exc}")
        failed = True

    section("PaddleOCR initialization")
    try:
        from paddleocr import PaddleOCR

        use_gpu = os.environ.get("PADDLEOCR_USE_GPU", "true").lower() in ("1", "true", "yes", "on")
        gpu_id = int(os.environ.get("PADDLEOCR_GPU_ID", "0"))
        PaddleOCR(
            use_angle_cls=True,
            lang="ch",
            use_gpu=use_gpu,
            gpu_id=gpu_id,
            show_log=False,
            ocr_version="PP-OCRv3",
        )
        print(f"PaddleOCR initialized with use_gpu={use_gpu} gpu_id={gpu_id}")
    except Exception as exc:
        print(f"PaddleOCR initialization failed: {exc}")
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

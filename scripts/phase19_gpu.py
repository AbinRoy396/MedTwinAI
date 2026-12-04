"""Measure CUDA driver allocation and, when available, a PyTorch CUDA operation."""
import ctypes
import json
import sys


def driver_smoke():
    if sys.platform != "win32":
        return {"status": "Windows driver probe unavailable on this platform"}
    cuda = ctypes.WinDLL("nvcuda.dll")
    size = 4 * 1024 * 1024
    device = ctypes.c_int()
    context = ctypes.c_void_p()
    pointer = ctypes.c_uint64()
    version = ctypes.c_int()

    def require(name, *args):
        code = getattr(cuda, name)(*args)
        if code:
            raise RuntimeError(f"{name} returned CUDA error {code}")

    require("cuInit", 0)
    require("cuDriverGetVersion", ctypes.byref(version))
    require("cuDeviceGet", ctypes.byref(device), 0)
    require("cuDevicePrimaryCtxRetain", ctypes.byref(context), device)
    try:
        require("cuCtxSetCurrent", context)
        require("cuMemAlloc_v2", ctypes.byref(pointer), ctypes.c_size_t(size))
        try:
            require("cuMemsetD32_v2", pointer, 19, ctypes.c_size_t(size // 4))
            value = ctypes.c_uint32()
            require("cuMemcpyDtoH_v2", ctypes.byref(value), pointer, ctypes.c_size_t(4))
            if value.value != 19:
                raise RuntimeError("CUDA transfer did not preserve value")
        finally:
            require("cuMemFree_v2", pointer)
    finally:
        require("cuCtxSetCurrent", ctypes.c_void_p())
        require("cuDevicePrimaryCtxRelease_v2", device)
    return {"status": "passed", "driver_api_version": version.value, "bytes_allocated_and_freed": size}


def torch_smoke():
    try:
        import torch
    except ImportError:
        return {"available": False, "reason": "PyTorch unavailable"}
    report = {"version": torch.__version__, "build_cuda": torch.version.cuda,
              "available": torch.cuda.is_available()}
    if report["available"]:
        vector = torch.tensor([2., 3., 4.], device="cuda")
        output = vector.square().sum().item()
        if output != 29:
            raise RuntimeError("Unexpected tensor result")
        report.update(result=output, peak_allocated_bytes=torch.cuda.max_memory_allocated())
        del vector
        torch.cuda.empty_cache()
        report["allocated_after_cleanup"] = torch.cuda.memory_allocated()
    return report


if __name__ == "__main__":
    try:
        driver = driver_smoke()
    except (OSError, RuntimeError) as error:
        driver = {"status": "failed", "reason": str(error)}
    print(json.dumps({"driver": driver, "torch": torch_smoke()}, indent=2))

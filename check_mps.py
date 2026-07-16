"""Kiểm tra PyTorch có dùng được GPU của M1 (MPS) hay không."""

import platform

import torch

print(f"Python     : {platform.python_version()} ({platform.machine()})")
print(f"PyTorch    : {torch.__version__}")
print(f"MPS có sẵn : {torch.backends.mps.is_available()}")
print(f"MPS đã build: {torch.backends.mps.is_built()}")

if not torch.backends.mps.is_available():
    raise SystemExit("MPS không dùng được — sẽ phải chạy bằng CPU, chậm hơn nhiều lần.")

# Chạy thử một phép nhân ma trận trên GPU để chắc chắn MPS thực sự hoạt động,
# chứ không chỉ báo là "có sẵn".
x = torch.rand(1000, 1000, device="mps")
y = x @ x
torch.mps.synchronize()
print(f"Phép thử trên GPU: OK (kết quả {tuple(y.shape)}, tổng {y.sum().item():.1f})")
print("\nMôi trường sẵn sàng.")

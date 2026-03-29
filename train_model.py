import torch
from ultralytics import YOLO

# ==============================
# CHECK GPU
# ==============================
gpu_available = torch.cuda.is_available()
print("GPU available:", gpu_available)

# ==============================
# DATASET PATH
# ==============================
DATA_YAML = r"C:/Users/Ramya/Downloads/classroom.v2i.yolov8/data.yaml"

# ==============================
# LOAD BEST MODEL (YOLOv8x)
# ==============================
model = YOLO("yolov8s.pt")

# ==============================
# TRAIN MODEL
# ==============================
model.train(
    data=DATA_YAML,
    epochs=200,
    imgsz=640,                         # increase to 800 or 1024 if GPU strong
    batch=4 if not gpu_available else 8,
    workers=4,
    device=0 if gpu_available else "cpu",
    pretrained=True,
    cache=True,
    patience=50,
    optimizer="AdamW",
    lr0=0.001,
    name="classroom_capacity_model_best"
)

print("\nTraining complete!")
print("Best model saved at:")
print("runs/detect/classroom_capacity_model_best/weights/best.pt")
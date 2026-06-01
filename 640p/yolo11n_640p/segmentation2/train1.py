from ultralytics import YOLO
import torch

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {device}")

if __name__ == "__main__":

    # Initialize the model
    model = YOLO("C:\\Users\\billy\\Desktop\\pattern_yolo\\yolo_models\\yolo11s-seg.pt")

    # Train the model and set output directory to 'runs2' with automatic increment
    model.train(
        data="C:\\Users\\billy\\Desktop\\pattern_yolo\\640p\\yolo11n_640p\\segmentation2\\data2\\data.yaml",
        epochs=50,
        imgsz=640,
        batch=32,
        device='cuda',
        save_period=7,  # Save every 10 epochs
        workers=8,  # Increase dataloader workers
        project="C:\\Users\\billy\\Desktop\\pattern_yolo\\640p\\yolo11n_640p\\segmentation2\\run"  # Output directory with automatic increment
        # No 'name' parameter here to enable automatic run numbering
    )
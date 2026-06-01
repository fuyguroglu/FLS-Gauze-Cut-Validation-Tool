from ultralytics.data.converter import convert_coco

# File paths for COCO annotations and dataset
train_annotations = "640p\\data\\train"  # Path to COCO train JSON file
val_annotations = "640p\\data\\valid"      # Path to COCO val JSON file

# Convert training annotations to YOLO format
convert_coco(labels_dir=train_annotations, use_segments=True)
print(f"Training annotations converted: {train_annotations}")

# Convert validation annotations to YOLO format
convert_coco(labels_dir=val_annotations, use_segments=True)
print(f"Validation annotations converted: {val_annotations}")
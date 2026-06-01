import os
from pathlib import Path

def find_and_delete_mismatched_files(images_path, labels_path, image_ext='.jpg', label_ext='.txt'):
    """
    Compare two folders, find files that don't have matching pairs, and delete them.
    
    Args:
        images_path (str): Path to the images folder
        labels_path (str): Path to the labels folder
        image_ext (str): Extension of image files (default: '.jpg')
        label_ext (str): Extension of label files (default: '.txt')
    
    Returns:
        tuple: Lists of deleted files (deleted_images, deleted_labels)
    """
    # Get all files in both directories
    image_files = {Path(f).stem for f in os.listdir(images_path) 
                  if f.endswith(image_ext)}
    label_files = {Path(f).stem for f in os.listdir(labels_path) 
                  if f.endswith(label_ext)}
    
    # Find mismatches
    images_without_labels = sorted(list(image_files - label_files))
    labels_without_images = sorted(list(label_files - image_files))
    
    # Delete and print images without labels
    print(f"\nDeleting {len(images_without_labels)} images without labels:")
    for img in images_without_labels:
        file_path = os.path.join(images_path, f"{img}{image_ext}")
        try:
            os.remove(file_path)
            print(f"- Deleted: {img}{image_ext}")
        except OSError as e:
            print(f"- Error deleting {img}{image_ext}: {e}")
        
    # Delete and print labels without images
    print(f"\nDeleting {len(labels_without_images)} labels without images:")
    for lbl in labels_without_images:
        file_path = os.path.join(labels_path, f"{lbl}{label_ext}")
        try:
            os.remove(file_path)
            print(f"- Deleted: {lbl}{label_ext}")
        except OSError as e:
            print(f"- Error deleting {lbl}{label_ext}: {e}")
    
    return images_without_labels, labels_without_images

# Example usage
if __name__ == "__main__":
    # Replace these paths with your actual folder paths
    images_folder = "C:\\Users\\billy\\Desktop\\pattern_yolo\\640p\\yolo11n_640p\\segmentation2\\data2\\valid\\images"
    labels_folder = "C:\\Users\\billy\\Desktop\\pattern_yolo\\640p\\yolo11n_640p\\segmentation2\\data2\\valid\\labels"
    
    # Call the function
    deleted_images, deleted_labels = find_and_delete_mismatched_files(
        images_folder, 
        labels_folder,
        image_ext='.jpg',  # Change this to match your image extension
        label_ext='.txt'   # Change this to match your label extension
    )
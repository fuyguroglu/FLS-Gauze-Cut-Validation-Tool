import os
from pathlib import Path

def find_mismatched_files(images_path, labels_path, image_ext='.jpg', label_ext='.txt'):
    """
    Compare two folders and find files that don't have matching pairs.
    
    Args:
        images_path (str): Path to the images folder
        labels_path (str): Path to the labels folder
        image_ext (str): Extension of image files (default: '.jpg')
        label_ext (str): Extension of label files (default: '.txt')
    
    Returns:
        tuple: Lists of files without matches (images_without_labels, labels_without_images)
    """
    # Get all files in both directories
    image_files = {Path(f).stem for f in os.listdir(images_path) 
                  if f.endswith(image_ext)}
    label_files = {Path(f).stem for f in os.listdir(labels_path) 
                  if f.endswith(label_ext)}
    
    # Find mismatches
    images_without_labels = sorted(list(image_files - label_files))
    labels_without_images = sorted(list(label_files - image_files))
    
    # Print results
    print(f"\nFound {len(images_without_labels)} images without labels:")
    for img in images_without_labels:
        print(f"- {img}{image_ext}")
        
    print(f"\nFound {len(labels_without_images)} labels without images:")
    for lbl in labels_without_images:
        print(f"- {lbl}{label_ext}")
    
    return images_without_labels, labels_without_images

# Example usage
if __name__ == "__main__":
    # Replace these paths with your actual folder paths
    images_folder = "640p\\data2\\train\\images"
    labels_folder = "640p\\data2\\train\\labels"
    
    # Call the function
    mismatched_images, mismatched_labels = find_mismatched_files(
        images_folder, 
        labels_folder,
        image_ext='.jpg',  # Change this to match your image extension
        label_ext='.txt'   # Change this to match your label extension
    )
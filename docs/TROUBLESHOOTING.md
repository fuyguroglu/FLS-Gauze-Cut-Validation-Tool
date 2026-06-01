# Troubleshooting Guide

Common issues and their solutions for the Gauze Cut Validation Tool.

## Installation Issues

### Issue: Tkinter Not Found

**Error:**
```
ModuleNotFoundError: No module named '_tkinter'
```

**Solution:**

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install python3-tk
```

**Linux (Fedora/RHEL):**
```bash
sudo dnf install python3-tkinter
```

**macOS:**
```bash
# Tkinter should be included with Python
# If missing, reinstall Python:
brew install python-tk
```

**Windows:**
- Tkinter is usually included
- If missing, reinstall Python from python.org
- Ensure "tcl/tk and IDLE" is checked during installation

---

### Issue: CUDA Not Available

**Error:**
```
RuntimeError: CUDA out of memory
# or
torch.cuda.is_available() returns False
```

**Solution:**

1. **Check CUDA Installation:**
```bash
nvidia-smi
```

2. **Install CUDA-enabled PyTorch:**
```bash
# Visit https://pytorch.org/get-started/locally/
# Example for CUDA 11.8:
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

3. **Verify GPU Access:**
```python
import torch
print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0))
```

4. **Fallback to CPU:**
If GPU isn't available, the tool will work on CPU (slower):
```python
# Code automatically falls back to CPU
# Expect 5-10x slower inference
```

---

### Issue: OpenCV Import Error

**Error:**
```
ImportError: libGL.so.1: cannot open shared object file
```

**Solution (Linux):**
```bash
sudo apt-get install libgl1-mesa-glx
sudo apt-get install libglib2.0-0
```

---

## Circle Detection Issues

### Issue: Cannot Detect Circles

**Error:**
```
"Could not detect both inner and outer circles"
```

**Possible Causes and Solutions:**

**1. Poor Image Quality**
- Use images with clear, dark circle lines
- Ensure good lighting and contrast
- Avoid shadows or reflections
- Recommended: White background, dark blue/black lines

**2. Incorrect Adaptive Threshold Parameters**

Modify in code (src/main.py, line 275-282):
```python
binary = cv2.adaptiveThreshold(
    gray,
    255,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
    cv2.THRESH_BINARY_INV,
    blockSize=21,  # Try 15, 21, or 25
    C=2            # Try 1, 2, or 5
)
```

**3. Low Circularity**

If circles are too irregular, adjust minimum threshold:
```python
# In get_largest_circular_contours() method
min_circularity=0.6  # Try 0.5, 0.6, or 0.7
```

**4. Debug Steps:**
```bash
# Use Circle Cutter tool to see detection pipeline
python src/new_approach.py
# Click "Analyze Cut" to see debug visualization
```

---

### Issue: Wrong Circles Detected

**Problem:** Tool detects wrong contours as circles

**Solution:**

**Increase Minimum Area Threshold:**
```python
# In get_largest_circular_contours()
if area > 100:  # Increase to 500 or 1000
```

**Adjust Number of Contours:**
```python
# Get more candidates to choose from
filtered_contours = self.get_largest_circular_contours(contours, n=10)
```

**Visual Inspection:**
- Use debug visualization to see all detected contours
- Check which ones are being selected
- Adjust area and circularity thresholds accordingly

---

## Model Issues

### Issue: Model File Not Found

**Error:**
```
FileNotFoundError: models/segmentation/small.pt
```

**Solution:**

**Option 1: Use Existing Model**
```bash
# Check if model exists elsewhere
find . -name "*.pt" -type f

# If found in different location, update path in src/main.py:
model_path='640p/yolo11n_640p/segmentation/run/train4/weights/best.pt'
```

**Option 2: Download Pre-trained Model**
```bash
# Download YOLOv11n-seg base model
wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov11n-seg.pt
mv yolov11n-seg.pt models/segmentation/small.pt
```

**Option 3: Train Your Own**
```bash
python 640p/yolo11n_640p/segmentation/train1.py
# Then copy weights:
cp 640p/yolo11n_640p/segmentation/run/train/weights/best.pt models/segmentation/small.pt
```

---

### Issue: Segmentation Returns None

**Error:** Analysis fails silently or shows error

**Debugging Steps:**

1. **Check Model Loading:**
```python
from ultralytics import YOLO
model = YOLO('models/segmentation/small.pt')
print("Model loaded successfully")
```

2. **Test Inference:**
```python
results = model.predict('test_image.jpg')
print(f"Results: {results}")
print(f"Masks: {results[0].masks}")
```

3. **Verify Input Image:**
```python
import cv2
img = cv2.imread('test_image.jpg')
print(f"Image shape: {img.shape}")
print(f"Image dtype: {img.dtype}")
```

4. **Common Fixes:**
- Ensure image is in BGR format (OpenCV default)
- Check image is not corrupted
- Verify model is segmentation model (not detection)
- Try with different test images

---

## GUI Issues

### Issue: GUI Doesn't Respond

**Problem:** GUI freezes during processing

**Explanation:** Long operations block the GUI thread

**Workaround:**
- Processing 50+ samples can take time
- GUI will appear frozen but is still working
- Check console for progress messages
- Wait for completion

**Future Enhancement:** Add progress bar and threading

---

### Issue: Canvas Not Updating

**Problem:** Image doesn't display after loading

**Solution:**

1. **Check Image Path:**
```python
# Verify path is valid
import os
print(os.path.exists(image_path))
```

2. **Check Image Format:**
```python
# PIL/Tk supports: PNG, JPG, GIF, BMP
# Ensure image is in compatible format
```

3. **Force GUI Update:**
```python
# Add after display_opencv_image()
self.root.update()
```

---

## Analysis Issues

### Issue: High Error Rates

**Problem:** MAE > 5000 pixels, MAPE > 20%

**Diagnosis:**

1. **Check Calibration:**
```python
# Verify mm/pixel conversion is correct
# Expected: 0.35-0.40 for 640p images
mm_per_pixel = self.calculate_mm_per_pixel()
print(f"Conversion rate: {mm_per_pixel}")
```

2. **Verify Synthetic Parameters:**
```python
# Ensure parameters match actual cutting
radius_factor = 7.0  # Adjust based on actual
noise_level = 0.03   # Match real cutting irregularity
```

3. **Check Model Performance:**
- Model may need retraining
- Use more diverse training data
- Increase training epochs

---

### Issue: Radial Analysis Missing

**Problem:** No radius plot generated

**Check:**

1. **Matplotlib Installation:**
```bash
pip install matplotlib
```

2. **Verify Contour Detection:**
```python
# Ensure contours are detected
if contours:
    print("Contours found")
else:
    print("No contours detected")
```

3. **Check File Permissions:**
```bash
# Ensure write permission in output directory
ls -la output/
```

---

## Performance Issues

### Issue: Slow Processing

**Problem:** Analysis takes very long

**Optimization:**

1. **Use GPU:**
```bash
# Verify GPU is being used
python -c "import torch; print(torch.cuda.is_available())"
```

2. **Reduce Image Size:**
```python
# Resize before processing
img = cv2.resize(img, (640, 480))
```

3. **Reduce Samples:**
```
# For testing, use fewer samples
Number of samples: 5-10 instead of 50-100
```

4. **Profile Code:**
```bash
python -m cProfile -o profile.stats src/main.py
# Analyze with snakeviz
pip install snakeviz
snakeviz profile.stats
```

---

## Data Issues

### Issue: Color Preset Not Working

**Problem:** Custom colors not detected properly

**Solution:**

1. **Sample Colors from Image:**
```python
import cv2
import numpy as np

img = cv2.imread('test_image.jpg')
# Click to get pixel color
color = img[y, x]  # BGR format
print(f"RGB: [{color[2]}, {color[1]}, {color[0]}]")
```

2. **Adjust Tolerance:**
```json
{
    "rgb": [198, 219, 236],
    "tolerance": 10.0  // Increase if colors vary
}
```

3. **Test Preset:**
```bash
# Load image with new preset
# Verify circles are detected
```

---

## Training Issues

### Issue: Training Fails

**Error:**
```
RuntimeError: DataLoader worker exited unexpectedly
```

**Solutions:**

1. **Check Data Paths:**
```yaml
# In data.yaml
path: /absolute/path/to/data
train: train/images
val: valid/images
```

2. **Verify Annotations:**
```bash
# Check label files exist
ls 640p/yolo11n_640p/segmentation/data/train/labels/
```

3. **Reduce Workers:**
```python
# In training script
model.train(workers=0)  # Or workers=2
```

---

## Output Issues

### Issue: No Output Generated

**Problem:** Analysis completes but no files saved

**Check:**

1. **Directory Permissions:**
```bash
ls -la output/
chmod 755 output/
```

2. **Disk Space:**
```bash
df -h
```

3. **Path Issues:**
```python
# Verify output directory exists
import os
os.makedirs('output', exist_ok=True)
os.makedirs('analysis_data', exist_ok=True)
```

---

## Common Error Messages

### "Image dimensions do not match"

**Cause:** Processing images with different sizes

**Fix:** Resize all images to same resolution:
```python
img = cv2.resize(img, (640, 480))
```

---

### "Contour area too small"

**Cause:** Detected objects are too small

**Fix:** Adjust minimum area threshold:
```python
if area > 100:  # Decrease to 50 or increase to 200
```

---

### "XOR operation failed"

**Cause:** Mask dimension mismatch

**Fix:** Ensure all masks have same dimensions as image:
```python
mask = np.zeros((h, w), dtype=np.uint8)
```

---

## Getting More Help

### Enable Debug Logging

Add to top of script:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Check System Info

```bash
python --version
pip list | grep -E "opencv|torch|ultralytics"
nvidia-smi  # For GPU info
```

### Report Issues

When reporting bugs, include:
1. Operating system and version
2. Python version
3. Full error traceback
4. Steps to reproduce
5. Sample images (if possible)
6. Output of:
```bash
pip freeze > environment.txt
```

### Community Support

- Check GitHub issues for similar problems
- Search closed issues for solutions
- Open new issue with detailed information
- Join project discussions

## Prevention Tips

1. **Always test with sample data first**
2. **Keep backups of working configurations**
3. **Update dependencies regularly**
4. **Monitor disk space**
5. **Validate input images before processing**
6. **Document custom modifications**
7. **Use version control for code changes**

## Advanced Debugging

### Interactive Debugging

Use Python debugger:
```python
import pdb; pdb.set_trace()
```

Or with iPython:
```bash
pip install ipython
ipython src/main.py
```

### Visual Debugging

Save intermediate steps:
```python
cv2.imwrite('debug_gray.jpg', gray)
cv2.imwrite('debug_binary.jpg', binary)
cv2.imwrite('debug_contours.jpg', contour_viz)
```

This helps identify where processing fails.

# API Reference

Technical documentation for the Gauze Cut Validation Tool codebase.

## Core Modules

### src/main.py - Validation GUI

Main application for gauze cut validation with YOLO segmentation.

#### Class: ValidationGUI

Main GUI class for the validation tool.

**Constructor:**
```python
ValidationGUI(root: tk.Tk)
```

**Key Attributes:**
- `current_image`: Currently loaded image (numpy array)
- `inner_mask`: Binary mask of inner boundary
- `outer_mask`: Binary mask of outer boundary
- `inner_contour`: Contour points of inner circle
- `outer_contour`: Contour points of outer circle
- `center_point`: (x, y) tuple of center point
- `radius_factor`: Circle size control parameter
- `noise_level`: Edge irregularity parameter
- `n_points`: Number of edge detail points

**Key Methods:**

##### load_image()
```python
def load_image(self) -> None
```
Opens file dialog to load reference gauze image.

**Returns:** None

**Side Effects:** Sets `self.current_image` and displays image

---

##### analyze_circles()
```python
def analyze_circles(self) -> None
```
Detects and analyzes inner and outer circle contours using adaptive thresholding.

**Algorithm:**
1. Convert to grayscale
2. Apply adaptive threshold (blockSize=21, C=2)
3. Find contours
4. Filter by circularity (>0.6)
5. Select two largest circular contours
6. Create binary masks

**Returns:** None

**Side Effects:**
- Sets `self.inner_contour` and `self.outer_contour`
- Sets `self.inner_mask` and `self.outer_mask`
- Displays visualization

**Raises:** MessageBox error if <2 circles detected

---

##### run_synthetic_tests(n_samples)
```python
def run_synthetic_tests(self, n_samples: int) -> None
```
Generates synthetic cut samples and analyzes model performance.

**Parameters:**
- `n_samples` (int): Number of synthetic samples to generate

**Process:**
1. Generate irregular circle cut
2. Create mask analysis
3. Run YOLO segmentation
4. Compare results
5. Calculate metrics
6. Save visualizations and CSV

**Output Files:**
- `output/{timestamp}_run/original/sample_{i}.jpg`
- `output/{timestamp}_run/mask_analysis/sample_{i}.jpg`
- `output/{timestamp}_run/segmentation_analysis/sample_{i}.jpg`
- `analysis_data/analysis_{timestamp}.csv`

**Metrics Calculated:**
- MAE (pixels)
- MAE (mm²)
- MAPE (% of mask area)
- MAPE (% of analysis mask)

---

##### analyze_real_image()
```python
def analyze_real_image(self) -> None
```
Loads and analyzes a real cut gauze image using YOLO segmentation.

**Process:**
1. Load image via file dialog
2. Run YOLO segmentation
3. Compare against ground truth masks
4. Perform radial analysis (360°)
5. Generate plots and visualizations
6. Save results

**Output Files:**
- `output/{timestamp}_analysis/original.jpg`
- `output/{timestamp}_analysis/contours.jpg`
- `output/{timestamp}_analysis/analysis.jpg`
- `output/{timestamp}_analysis/radius_plot.png`
- `output/{timestamp}_analysis/deviation_plot.png`
- `output/{timestamp}_analysis/analysis_results.txt`

**Metrics:**
- Undercut/overcut pixels
- Accuracy percentage
- Max/mean/std deviation (mm)

---

##### calculate_mm_per_pixel()
```python
def calculate_mm_per_pixel(self) -> float
```
Calculates conversion rate from pixels to millimeters.

**Algorithm:**
1. Extract horizontal diameter from inner contour
2. Extract vertical diameter from inner contour
3. Average the two measurements
4. Divide known diameter (48mm) by pixel diameter

**Returns:**
- `float`: Conversion rate in mm/pixel

**Typical Values:**
- 640p images: 0.35-0.40 mm/pixel
- 1080p images: 0.20-0.25 mm/pixel

---

##### get_circularity(contour)
```python
def get_circularity(self, contour: np.ndarray) -> float
```
Calculates circularity metric for a contour.

**Parameters:**
- `contour` (np.ndarray): OpenCV contour

**Formula:**
```
Circularity = 4π × Area / Perimeter²
```

**Returns:**
- `float`: Circularity value (1.0 = perfect circle)

**Interpretation:**
- 1.0: Perfect circle
- 0.8-1.0: Very circular
- 0.6-0.8: Moderately circular
- <0.6: Not circular

---

### src/new_approach.py - Circle Cutter GUI

Interactive circle cutting tool with automatic contour detection.

#### Class: CircleCutterGUI

**Key Differences from ValidationGUI:**
- Automatic center point detection
- Live cutting preview
- Contour-based circle generation
- Debug visualization pipeline

**Key Methods:**

##### find_center_from_contours(image)
```python
def find_center_from_contours(self, image: np.ndarray) -> tuple
```
Automatically detects center point from circular contours.

**Parameters:**
- `image` (np.ndarray): Input image

**Returns:**
- `tuple`: (center_x, center_y) or None if not found

**Algorithm:**
1. Detect circular contours
2. Use second largest (inner contour)
3. Calculate center of mass
4. Return (cx, cy)

---

##### process_image_with_parameters(points)
```python
def process_image_with_parameters(self, points=None) -> np.ndarray
```
Creates synthetic cut using specified or detected contours.

**Parameters:**
- `points` (np.ndarray, optional): Cut contour points

**Returns:**
- `np.ndarray`: Processed image with cut applied

**Algorithm:**
1. Create binary mask from points
2. Sample background texture from corners
3. Replace non-cut area with texture
4. Keep cut area from original image

---

##### debug_line_detection(image)
```python
def debug_line_detection(self, image: np.ndarray) -> np.ndarray
```
Creates visualization showing detection pipeline.

**Returns:**
- `np.ndarray`: 2x2 grid showing:
  - Top-left: Original image
  - Top-right: Grayscale
  - Bottom-left: Adaptive threshold
  - Bottom-right: Detected contours

---

## Utility Functions

### create_irregular_circle()

**In src/main.py:**
```python
def create_irregular_circle(
    center: tuple,
    radius: float,
    n_points: int = 50,
    noise_level: float = 0.03
) -> np.ndarray
```

**Parameters:**
- `center` (tuple): (x, y) center coordinates
- `radius` (float): Base radius
- `n_points` (int): Number of points on circle
- `noise_level` (float): Irregularity factor (0.0-0.1)

**Returns:**
- `np.ndarray`: Array of (x, y) points defining irregular circle

**Algorithm:**
1. Generate regular circle points
2. Add radial noise
3. Add angular noise
4. Smooth with spline interpolation
5. Return smoothed points

---

**In src/new_approach.py:**
```python
def create_irregular_circle(
    inner_contour: np.ndarray,
    outer_contour: np.ndarray,
    n_points: int = 50,
    noise_level: float = 0.03
) -> np.ndarray
```

**Parameters:**
- `inner_contour` (np.ndarray): Inner boundary contour
- `outer_contour` (np.ndarray): Outer boundary contour
- `n_points` (int): Number of points
- `noise_level` (float): Irregularity factor

**Returns:**
- `np.ndarray`: Points midway between boundaries with noise

**Algorithm:**
1. Calculate centers of both contours
2. Calculate average radii
3. Target radius = (inner + outer) / 2
4. Resample inner contour to n_points
5. Scale to target radius
6. Add noise and smooth

---

### run_yolo_segmentation()

```python
def run_yolo_segmentation(
    image: np.ndarray,
    model_path: str = 'models/segmentation/small.pt'
) -> np.ndarray
```

**Parameters:**
- `image` (np.ndarray): Input image in BGR format
- `model_path` (str): Path to YOLO model weights

**Returns:**
- `np.ndarray`: Binary mask (255=gauze, 0=background) or None

**Process:**
1. Load YOLO model
2. Save image temporarily
3. Run prediction
4. Extract mask from results
5. Threshold mask at 0.5
6. Return binary mask

**Error Handling:**
- Returns None if segmentation fails
- Cleans up temporary files
- Catches and prints exceptions

---

### get_background_texture()

```python
def get_background_texture(
    img: np.ndarray,
    mask: np.ndarray,
    sample_size: int = 100
) -> np.ndarray
```

**Parameters:**
- `img` (np.ndarray): Source image
- `mask` (np.ndarray): Binary mask
- `sample_size` (int): Size of corner samples

**Returns:**
- `np.ndarray`: Array of background pixels

**Algorithm:**
1. Sample from four corners
2. Extract pixels where mask=0
3. Combine all samples
4. Return as flat array

---

### create_textured_background()

```python
def create_textured_background(
    img_shape: tuple,
    texture_samples: np.ndarray
) -> np.ndarray
```

**Parameters:**
- `img_shape` (tuple): (height, width, channels)
- `texture_samples` (np.ndarray): Sample pixels

**Returns:**
- `np.ndarray`: Background image with texture

**Algorithm:**
1. Generate random indices
2. Sample from texture_samples
3. Reshape to image dimensions
4. Return textured background

---

## Configuration Files

### data/color_preset.json

**Structure:**
```json
{
    "created_date": "YYYY-MM-DD HH:MM:SS",
    "colors": [
        {
            "rgb": [R, G, B],
            "tolerance": float
        }
    ],
    "morphological_operations": [
        {
            "operation_type": "close|open|erode|dilate",
            "kernel_size": int
        }
    ]
}
```

**Usage:**
Currently stored but not actively used in main code. Reserved for future color-based detection features.

---

### data/test_preset.json

**Structure:**
```json
{
    "created_date": "YYYY-MM-DD HH:MM:SS",
    "colors": [...],
    "morphological_operations": [...]
}
```

Similar to color_preset.json but for testing configurations.

---

## Data Formats

### YOLO Label Format

**Detection:**
```
class_id center_x center_y width height
```
Values normalized to 0-1

**Segmentation:**
```
class_id x1 y1 x2 y2 x3 y3 ...
```
Polygon points normalized to 0-1

---

### Analysis CSV Format

```csv
Sample,Mask_Undercuts,Mask_Overcuts,Seg_Undercuts,Seg_Overcuts,Abs_Error
1,2450,1820,2380,1900,150
2,2510,1750,2420,1820,160
...
Metric,Value
MAE (pixels),155.5
MAE (mm²),21.3
MAPE (% of mask area),2.8
MAPE (% of analysis mask),3.1
```

---

### Analysis Results Text Format

```
Analysis Results for image_name.jpg
Timestamp: YYYYMMDD_HHMMSS
Image dimensions: WIDTHxHEIGHT
Total valid area pixels: XXXXX
Undercut pixels: XXXX
Overcut pixels: XXXX
Total error pixels: XXXX
Total error mm2: XX.XX
Accuracy: 0.XX

Radial Analysis Results:
Maximum deviation: X.XX mm
Mean deviation: X.XX mm
Standard deviation: X.XX mm
```

---

## Constants and Thresholds

### Quality Standards

```python
INNER_RADIUS_MM = 24.0   # Minimum acceptable radius
OUTER_RADIUS_MM = 25.5   # Maximum acceptable radius
KNOWN_DIAMETER_MM = 48.0  # Inner circle diameter for calibration
```

### Detection Parameters

```python
ADAPTIVE_THRESH_BLOCK_SIZE = 21
ADAPTIVE_THRESH_C = 2
MIN_CIRCULARITY = 0.6
MIN_CONTOUR_AREA = 100
```

### Default GUI Parameters

```python
DEFAULT_RADIUS_FACTOR = 7.0
DEFAULT_NOISE_LEVEL = 0.03
DEFAULT_N_POINTS = 50
DEFAULT_N_SAMPLES = 10
```

---

## Dependencies

### Required Packages

```python
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
from PIL import Image, ImageTk
import numpy as np
import os
from scipy.interpolate import splprep, splev
import csv
from datetime import datetime
from ultralytics import YOLO
import matplotlib.pyplot as plt
```

### Version Requirements

See `requirements.txt` for specific version constraints.

---

## Error Handling

### Common Exceptions

**FileNotFoundError:**
- Model file not found
- Image file not found

**ValueError:**
- Invalid parameter values
- Image dimension mismatch

**RuntimeError:**
- CUDA out of memory
- Model inference failure

**AttributeError:**
- Missing masks in YOLO results
- Invalid contour structure

---

## Extension Points

### Custom Model Integration

Replace `run_yolo_segmentation()` with custom segmentation:

```python
def run_custom_segmentation(image, model_path):
    # Load your model
    model = load_custom_model(model_path)

    # Run inference
    mask = model.predict(image)

    # Return binary mask
    return (mask > threshold).astype(np.uint8) * 255
```

### Custom Metrics

Add custom analysis metrics:

```python
def custom_metric(synthetic_mask, segmentation_mask):
    # Your metric calculation
    metric_value = calculate_custom_metric(
        synthetic_mask, segmentation_mask
    )
    return metric_value
```

### Custom Visualization

Override visualization methods:

```python
def create_custom_visualization(image, undercuts, overcuts):
    viz = image.copy()
    # Custom visualization logic
    return viz
```

---

## Performance Considerations

### Memory Usage

- Each image: ~1-5 MB in memory
- Model: ~10-50 MB depending on variant
- Batch processing: Linear growth with number of images

### Processing Time

Typical times (GPU):
- Image loading: 10-50 ms
- Circle detection: 50-100 ms
- YOLO segmentation: 50-200 ms
- Radial analysis: 100-200 ms
- Visualization: 50-100 ms

**Total per image: ~300-650 ms**

### Optimization Tips

1. Batch process images in loops
2. Load model once, reuse for all images
3. Resize large images before processing
4. Use GPU acceleration
5. Cache intermediate results

---

## Testing

### Unit Tests

```python
import unittest

class TestCircleDetection(unittest.TestCase):
    def test_circularity(self):
        # Create perfect circle contour
        circle = create_perfect_circle()
        circularity = get_circularity(circle)
        self.assertAlmostEqual(circularity, 1.0, places=2)
```

### Integration Tests

```python
def test_full_workflow():
    # Load test image
    gui = ValidationGUI(tk.Tk())
    gui.load_image('test_data/sample.jpg')

    # Analyze
    gui.analyze_circles()

    # Verify results
    assert gui.inner_contour is not None
    assert gui.outer_contour is not None
```

---

## Changelog

Track changes to the API:

- v1.0.0: Initial release
- v1.1.0: Added radial analysis
- v1.2.0: Improved contour detection
- v1.3.0: Added batch processing support

---

## Future API Enhancements

Planned additions:

1. Async processing for GUI responsiveness
2. REST API for web integration
3. Command-line interface
4. Batch processing API
5. Real-time camera feed support
6. Plugin system for custom metrics

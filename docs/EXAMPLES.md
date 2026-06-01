# Usage Examples

Detailed examples showing how to use the Gauze Cut Validation Tool for different scenarios.

## Example 1: Basic Validation Workflow

### Objective
Validate a single gauze cut image against quality standards.

### Steps

1. **Prepare Reference Image**
   - Load an uncut gauze with printed circle boundaries
   - Ensure good lighting and contrast
   - Image should show both inner and outer circle lines

2. **Run Validation GUI**
   ```bash
   python src/main.py
   ```

3. **Load and Analyze**
   ```
   1. Click "Load Original Gauze"
   2. Select: data/perfect_circle_uncut.jpg
   3. Click "Analyze Circles"
   4. Observe detected contours (blue=inner, green=outer)
   ```

4. **Set Center Point**
   - Click on the center of the circles
   - Red dot appears marking the center
   - Preview circle shows expected cut location

5. **Analyze Real Cut**
   ```
   1. Click "Analyze Real Image"
   2. Select a cut gauze image
   3. Choose visualization preference
   4. Review results
   ```

### Expected Output

```
Analysis Results:
- Undercut pixels: 2450
- Overcut pixels: 1820
- Accuracy: 0.94
- Max Deviation: 2.3 mm
- Mean Deviation: 0.8 mm
```

---

## Example 2: Synthetic Testing for Model Validation

### Objective
Generate 50 synthetic samples to evaluate model accuracy.

### Configuration

```
Circle Size: 7.0
Edge Irregularity: 0.03
Edge Detail: 50
Number of Samples: 50
```

### Steps

1. Load reference image and analyze circles (as in Example 1)
2. Click on center point
3. Click "Test Model"
4. Enter `50` for number of samples
5. Wait for processing (may take 2-3 minutes)

### Analysis

Check the CSV report:
```bash
cat analysis_data/analysis_YYYYMMDD_HHMMSS.csv
```

Look for:
- Consistent MAE across samples
- Low MAPE (< 5% is excellent)
- Similar undercut/overcut patterns

### Interpreting Results

**Good Model Performance:**
```
MAE: < 500 pixels
MAPE: < 3%
Consistent Abs_Error across samples
```

**Model Needs Improvement:**
```
MAE: > 2000 pixels
MAPE: > 10%
High variance in Abs_Error
```

---

## Example 3: Batch Image Analysis

### Objective
Analyze multiple cut gauze images from a production batch.

### Scenario

You have 20 images from a production run in `data/new_batch/`:
```
photo_20250102_125846.jpg
photo_20250102_130053.jpg
...
```

### Process

1. Load reference image once
2. Analyze circles once
3. For each image in batch:
   ```
   1. Click "Analyze Real Image"
   2. Select image
   3. Review and save results
   4. Repeat for next image
   ```

### Organizing Results

Results are automatically timestamped:
```
output/
├── 20250102_130000_analysis/
├── 20250102_130100_analysis/
├── 20250102_130200_analysis/
...
```

### Batch Report Generation

Create a summary report:
```python
import os
import pandas as pd

results = []
for folder in os.listdir('output'):
    if '_analysis' in folder:
        result_file = f'output/{folder}/analysis_results.txt'
        # Parse and collect results
        # results.append(data)

# Create summary DataFrame
summary = pd.DataFrame(results)
summary.to_csv('batch_summary.csv')
```

---

## Example 4: Custom Circle Cutting

### Objective
Use the Circle Cutter tool to create synthetic cuts with custom parameters.

### Steps

1. **Launch Circle Cutter**
   ```bash
   python src/new_approach.py
   ```

2. **Load Image**
   - Click "Load Image"
   - Tool automatically detects center point

3. **Adjust Parameters**
   ```
   Circle Size: 8.5 (smaller circle)
   Edge Irregularity: 0.05 (more irregular)
   Edge Detail: 75 (smoother edge)
   ```

4. **Preview Cut**
   - Click "Preview Cut"
   - Red contour shows where cut will be made
   - Adjust parameters as needed

5. **Analyze Cut Quality**
   - Click "Analyze Cut"
   - View debug visualization showing:
     - Original image
     - Grayscale conversion
     - Adaptive threshold
     - Detected circular contours

6. **Save Result**
   - Click "Save Image"
   - Choose output location
   - Saved image can be used for training

---

## Example 5: Training Data Preparation

### Objective
Prepare images for training a custom YOLO model.

### Generating Synthetic Training Data

```python
# Use the Circle Cutter to generate variations
parameters = [
    {'size': 6.0, 'noise': 0.02, 'points': 40},
    {'size': 7.0, 'noise': 0.03, 'points': 50},
    {'size': 8.0, 'noise': 0.04, 'points': 60},
]

# For each parameter set:
# 1. Load reference image
# 2. Set parameters
# 3. Generate 50 samples
# 4. Save to training directory
```

### Directory Structure

```
640p/yolo11n_640p/segmentation/data/
├── train/
│   ├── images/
│   │   ├── sample_001.jpg
│   │   ├── sample_002.jpg
│   │   ...
│   └── labels/
│       ├── sample_001.txt
│       ├── sample_002.txt
│       ...
└── valid/
    ├── images/
    └── labels/
```

---

## Example 6: Radial Analysis Interpretation

### Objective
Understand cutting patterns using radial analysis.

### Reading Radius Plot

The radius plot shows distance from center at every 0.5 degrees:

**Interpretation:**
- **Black line**: Actual measured radius
- **Gray dashed lines**: Inner/outer boundaries
- **Blue zone**: Acceptable cutting region
- **Red zones**: Undercuts (below inner boundary)
- **Green zones**: Overcuts (above outer boundary)

### Common Patterns

**Pattern 1: Consistent Undercut**
```
All measurements below inner boundary
→ Blade too close to center
→ Adjust cutting radius
```

**Pattern 2: Periodic Variation**
```
Sine wave pattern around boundaries
→ Eccentric cutting motion
→ Check centering mechanism
```

**Pattern 3: Local Anomalies**
```
Sharp spikes at specific angles
→ Blade irregularity or debris
→ Inspect cutting tool
```

---

## Example 7: Calibration and Conversion Rate

### Objective
Verify the mm/pixel conversion rate is accurate.

### Manual Verification

1. Load reference image
2. Click "Analyze Circles"
3. Measure displayed conversion rate
4. Physically measure actual gauze inner diameter
5. Calculate: `expected_rate = actual_mm / pixel_diameter`
6. Compare with displayed rate

### Expected Results

For standard gauze:
- Inner diameter: 48mm
- Typical conversion rate: 0.35-0.40 mm/pixel (for 640p images)

### Calibration Adjustment

If rates don't match:
1. Check image resolution
2. Verify physical measurements
3. Ensure reference circles are visible
4. Adjust known_diameter_mm in code if using different standard

---

## Example 8: Color Preset Customization

### Objective
Adapt the tool for different gauze colors or lighting.

### Editing Color Presets

Open `data/color_preset.json`:

```json
{
    "colors": [
        {
            "rgb": [198, 219, 236],
            "tolerance": 4.5
        }
    ],
    "morphological_operations": [
        {
            "operation_type": "close",
            "kernel_size": 3
        }
    ]
}
```

### Adding New Colors

For blue-tinted gauze:
```json
{
    "rgb": [180, 200, 220],
    "tolerance": 8.0
}
```

For yellow-tinted gauze:
```json
{
    "rgb": [220, 220, 180],
    "tolerance": 10.0
}
```

### Testing Color Presets

1. Modify `color_preset.json`
2. Load test image
3. Verify circle detection works
4. Adjust tolerance if needed

---

## Example 9: Performance Optimization

### Objective
Speed up analysis for production use.

### Optimization Techniques

**1. Reduce Image Resolution**
```python
# Resize large images before processing
img = cv2.resize(img, (640, 480))
```

**2. Use GPU Acceleration**
```python
# Ensure PyTorch uses CUDA
import torch
print(torch.cuda.is_available())  # Should be True
```

**3. Batch Processing**
Process multiple images in one model loading:
```python
model = YOLO('models/segmentation/small.pt')
for img_path in image_list:
    results = model.predict(img_path)
```

**4. Reduce Sample Count**
For quick validation, use fewer synthetic samples:
```
Test samples: 5-10 (quick check)
Full validation: 50-100 (comprehensive)
```

---

## Example 10: Integration with External Systems

### Objective
Export results to external quality control system.

### Export Format

Create JSON export:
```python
import json

analysis_result = {
    'timestamp': '2025-01-20T14:30:00',
    'image_id': 'batch_045_sample_12',
    'metrics': {
        'undercuts': 2450,
        'overcuts': 1820,
        'accuracy': 0.94,
        'max_deviation_mm': 2.3,
        'mean_deviation_mm': 0.8
    },
    'pass_fail': 'PASS' if accuracy > 0.90 else 'FAIL'
}

with open('qc_export.json', 'w') as f:
    json.dump(analysis_result, f, indent=2)
```

### Database Integration

Store results in SQLite:
```python
import sqlite3

conn = sqlite3.connect('gauze_qc.db')
cursor = conn.cursor()

cursor.execute('''
INSERT INTO quality_checks
(timestamp, image_id, accuracy, max_deviation)
VALUES (?, ?, ?, ?)
''', (timestamp, image_id, accuracy, max_deviation))

conn.commit()
```

---

## Tips and Best Practices

1. **Always use high-contrast reference images**
2. **Calibrate with multiple reference samples**
3. **Test synthetic parameters match real cutting**
4. **Keep training data diverse**
5. **Monitor model performance over time**
6. **Archive analysis results for trending**
7. **Regular model retraining with production data**

## Troubleshooting Examples

See `docs/TROUBLESHOOTING.md` for detailed solutions to common issues.

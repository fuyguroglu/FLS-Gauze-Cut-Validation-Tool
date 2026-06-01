# Quick Start Guide

Get up and running with the Gauze Cut Validation Tool in minutes.

## Installation

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd pattern_yolo
```

### Step 2: Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Verify Installation

```bash
python -c "import cv2, numpy, ultralytics; print('All dependencies installed successfully!')"
```

## First Run

### Using the Validation GUI

1. Start the application:
```bash
python src/main.py
```

2. Load a reference gauze image:
   - Click "Load Original Gauze"
   - Select an image with visible circle boundaries
   - Recommended: Use images from `data/` directory

3. Analyze the circles:
   - Click "Analyze Circles"
   - The tool will detect inner and outer contours
   - Blue line = inner boundary (minimum cut)
   - Green line = outer boundary (maximum cut)

4. Set parameters:
   - **Circle Size**: Adjust slider to match your desired cut size
   - **Edge Irregularity**: Set to 0.03 for realistic cuts
   - **Edge Detail**: Keep at 50 for balanced performance

5. Click on the image to set center point

6. Test the model:
   - Click "Test Model"
   - Enter number of synthetic samples (try 10 for first run)
   - Wait for processing
   - Results saved in `output/` and `analysis_data/`

7. Analyze real images:
   - Click "Analyze Real Image"
   - Select a cut gauze photo
   - View results showing undercuts (red) and overcuts (green)

## Understanding the Output

### Synthetic Test Results

After running synthetic tests, check:

```
output/TIMESTAMP_run/
├── original/           # Synthetic cut images
├── mask_analysis/      # Contour-based analysis
└── segmentation_analysis/  # YOLO model predictions

analysis_data/
└── analysis_TIMESTAMP.csv  # Detailed metrics
```

### CSV Metrics Explained

- **Mask_Undercuts**: Pixels cut inside inner boundary (contour-based)
- **Mask_Overcuts**: Pixels cut outside outer boundary (contour-based)
- **Seg_Undercuts**: Pixels cut inside inner boundary (YOLO-based)
- **Seg_Overcuts**: Pixels cut outside outer boundary (YOLO-based)
- **Abs_Error**: Total absolute difference between methods
- **MAE**: Mean Absolute Error in pixels
- **MAPE**: Mean Absolute Percentage Error

### Real Image Analysis Results

```
output/TIMESTAMP_analysis/
├── original.jpg        # Input image
├── contours.jpg        # Detected boundaries
├── analysis.jpg        # Undercuts/overcuts visualization
├── radius_plot.png     # 360-degree radius analysis
├── deviation_plot.png  # Cutting deviation graph
└── analysis_results.txt  # Summary statistics
```

## Common First-Time Issues

### Model File Not Found

**Error**: `FileNotFoundError: models/segmentation/small.pt`

**Solution**: Ensure YOLO model weights are in place
- Download pre-trained model or
- Train your own model using provided scripts

### No Circles Detected

**Issue**: "Could not detect both inner and outer circles"

**Solution**:
- Ensure reference image has clear circle boundaries
- Check image quality and contrast
- Try adjusting lighting
- Use images with dark lines on light background

### Python/Tkinter Issues

**Error**: `_tkinter.TclError` or GUI doesn't open

**Solution**:
- On Linux: `sudo apt-get install python3-tk`
- On Mac: Tkinter should be included with Python
- On Windows: Reinstall Python with Tcl/Tk support

## Next Steps

1. **Explore the Circle Cutter Tool**:
   ```bash
   python src/new_approach.py
   ```

2. **Train Custom Models**:
   - See `docs/TRAINING.md` for detailed instructions
   - Use your own gauze images
   - Improve accuracy for your specific use case

3. **Batch Processing**:
   - Process multiple images in sequence
   - Generate comprehensive reports
   - Compare different cutting techniques

4. **Advanced Configuration**:
   - Modify color presets in `data/color_preset.json`
   - Adjust tolerance thresholds
   - Customize visualization colors

## Getting Help

- Check `README.md` for detailed documentation
- Review `docs/EXAMPLES.md` for usage examples
- See `docs/TROUBLESHOOTING.md` for common issues
- Open an issue on GitHub for bugs or questions

## Video Tutorial

[Coming Soon] Watch our video walkthrough of the complete workflow.

Happy validating!

# Gauze Cut Validation Tool

A computer vision-based quality control system for validating circular cuts in medical gauze using YOLO (You Only Look Once) object detection and segmentation models.

## Overview

This tool provides automated validation of gauze cutting accuracy by comparing actual cuts against predefined quality standards. It uses deep learning-based segmentation to detect and analyze circular cuts, measuring deviations from ideal cutting zones.

## Research Background

This project implements the methodology described in the research paper:

**"Automated assessment of laparoscopic pattern cutting skills using computer vision and deep learning"**
Published in *Surgery* (2025)
[View Paper](https://www.surgjournal.com/article/S0039-6060(25)00392-7/abstract)

The research demonstrates:
- **98.32% accuracy** on synthetic test samples
- **Mean absolute error of 34.7 mm²** in cutting assessment
- YOLO-based deep learning model for specimen segmentation
- Automated, objective assessment replacing manual measurement

This implementation provides a practical, deployable system based on the peer-reviewed research, enabling standardized surgical skills evaluation for Fundamentals of Laparoscopic Surgery (FLS) pattern cutting tasks.

## Features

- **YOLO-Based Segmentation**: Uses YOLOv11 models for precise gauze detection and segmentation
- **Interactive GUI**: User-friendly Tkinter interface for image loading and analysis
- **Automated Quality Control**: Detects undercuts and overcuts in circular gauze pieces
- **Synthetic Data Generation**: Creates test samples with controlled parameters for model validation
- **Radial Analysis**: Provides detailed 360-degree analysis of cutting accuracy
- **Statistical Reporting**: Generates comprehensive CSV reports with accuracy metrics
- **Real-time Visualization**: Shows contours, tolerance zones, and cutting deviations

## Project Structure

```
pattern_yolo/
├── src/
│   ├── main.py              # Main validation GUI application
│   ├── new_approach.py      # Circle cutter GUI tool
│   └── main_XOR.py          # Alternative validation implementation
├── models/
│   ├── detection/           # YOLO detection model weights
│   └── segmentation/        # YOLO segmentation model weights
├── data/
│   ├── color_preset.json    # Color detection presets
│   ├── test_preset.json     # Test configuration
│   └── new_batch/           # Sample gauze images
├── 640p/
│   └── yolo11n_640p/        # 640p resolution YOLO training
│       ├── detection/       # Detection model training data
│       └── segmentation/    # Segmentation model training data
├── 1080p/                   # 1080p resolution YOLO training
├── output/                  # Analysis results and visualizations
├── analysis_data/           # CSV reports and metrics
└── yolo_models/             # Additional YOLO model files
```

## Installation

### Prerequisites

- Python 3.8+
- CUDA-compatible GPU (recommended for faster inference)

### Dependencies

Install required packages:

```bash
pip install -r requirements.txt
```

## Usage

### Validation GUI (main.py)

The main validation tool for analyzing gauze cutting quality:

```bash
python src/main.py
```

**Workflow:**

1. **Load Original Gauze**: Load a reference image with visible inner/outer circle boundaries
2. **Analyze Circles**: Automatically detect inner and outer circle contours
3. **Set Center Point**: Click to set the center point for synthetic cuts
4. **Test Model**: Generate synthetic samples to validate model accuracy
5. **Analyze Real Image**: Load and analyze actual cut gauze images

**Parameters:**

- **Circle Size** (3.0-20.0): Controls the radius of synthetic cuts
- **Edge Irregularity** (0.0-0.1): Adds realistic cutting imperfections
- **Edge Detail** (20-100): Number of points defining the cut edge

### Circle Cutter Tool (new_approach.py)

Interactive tool for creating and analyzing circular cuts:

```bash
python src/new_approach.py
```

**Features:**

- Automatic center point detection from contours
- Live preview of cutting parameters
- Cut analysis with undercut/overcut visualization
- Debug visualization showing detection pipeline

## Model Information

### Detection Model

- **Architecture**: YOLOv11n (nano variant)
- **Purpose**: Detect circular gauze objects in images
- **Training Data**: Custom dataset of gauze samples at 640p and 1080p

### Segmentation Model

- **Architecture**: YOLOv11n-seg
- **Purpose**: Precise pixel-level segmentation of gauze pieces
- **Model Path**: `models/segmentation/small.pt`
- **Input**: BGR format images
- **Output**: Binary mask (255 = gauze, 0 = background)

## Analysis Outputs

### Synthetic Testing

When running synthetic tests, the tool generates:

- **Original Images**: Synthetic cut samples in `output/{timestamp}_run/original/`
- **Mask Analysis**: Visualization using contour-based masks in `mask_analysis/`
- **Segmentation Analysis**: YOLO model predictions in `segmentation_analysis/`
- **CSV Report**: Detailed metrics in `analysis_data/analysis_{timestamp}.csv`

### Metrics

- **MAE (Mean Absolute Error)**: Average pixel difference between mask and segmentation
- **MAPE (Mean Absolute Percentage Error)**: Error as percentage of total area
- **Undercuts**: Pixels cut inside the minimum boundary
- **Overcuts**: Pixels cut outside the maximum boundary
- **Radial Deviation**: Distance deviations across 360 degrees

### Real Image Analysis

For actual gauze images, the tool provides:

- **Contour Visualization**: Shows detected inner/outer boundaries
- **Analysis Visualization**: Highlights undercuts (red) and overcuts (green)
- **Radial Plots**: Graphs showing cutting accuracy by angle
- **Deviation Plots**: Visual representation of cutting errors
- **Text Report**: Summary statistics saved in `analysis_results.txt`

## Quality Standards

The tool validates against the following standards:

- **Inner Boundary**: 24.0mm radius (minimum acceptable cut)
- **Outer Boundary**: 25.5mm radius (maximum acceptable cut)
- **Tolerance Zone**: Area between inner and outer boundaries
- **Conversion Rate**: Automatically calculated as mm/pixel from reference image

## Training Custom Models

### Data Preparation

1. Prepare images in YOLO format with annotations
2. Organize into train/valid/test splits
3. Configure `data.yaml` with paths and class names

### Training

Detection model:
```bash
python 640p/yolo11n_640p/detection/train1.py
```

Segmentation model:
```bash
python 640p/yolo11n_640p/segmentation/train1.py
```

## Visualization Examples

- **Green**: Acceptable cutting zone
- **Red**: Undercuts (too small)
- **Blue/Green**: Overcuts (too large)
- **Yellow**: Detected center point
- **Orange/Purple**: Measurement lines

## Technical Details

### Contour Detection

Uses adaptive thresholding with Gaussian kernel:
- **Block Size**: 21
- **Constant C**: 2
- **Mode**: Binary inverse

### Circularity Metric

Filters contours using circularity formula:
```
Circularity = 4π × Area / Perimeter²
```
- Perfect circle = 1.0
- Minimum threshold = 0.6

### Background Texture Sampling

Samples background from four corner regions to create realistic synthetic cuts with natural-looking backgrounds.

## Troubleshooting

**Issue**: Model fails to detect circles
- Ensure image has clear circular boundaries
- Check lighting and contrast
- Adjust adaptive threshold parameters

**Issue**: Segmentation returns None
- Verify model path: `models/segmentation/small.pt`
- Check if YOLO model file exists
- Ensure image format is compatible (JPG, PNG)

**Issue**: Accuracy is low
- Retrain model with more diverse data
- Adjust edge irregularity parameters
- Verify calibration image quality

## Performance

- **Inference Time**: ~50-200ms per image (GPU)
- **Accuracy**: >95% within tolerance zone
- **Supported Resolutions**: 640p and 1080p

## Future Enhancements

- Real-time camera feed processing
- Multi-gauge batch processing
- Deep learning-based anomaly detection
- Integration with manufacturing systems
- Mobile application support

## License

This project is provided as-is for educational and research purposes.

## Author

**Fuat Uyguroglu**
Cyprus International University

## Acknowledgments

- YOLOv11 by Ultralytics
- OpenCV community
- Original research: "Automated assessment of laparoscopic pattern cutting skills using computer vision and deep learning" (Surgery, 2025)

## Citation

If you use this software in your research, please see [CITATION.md](CITATION.md) for citation information.

## Contact

For questions, issues, or contributions, please open an issue on the [GitHub repository](https://github.com/fuyguroglu/FLS-Gauze-Cut-Validation-Tool).

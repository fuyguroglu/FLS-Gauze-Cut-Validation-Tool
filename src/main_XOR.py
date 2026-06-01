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
import scipy.interpolate
import matplotlib.pyplot as plt

# def run_yolo_segmentation(image, model_path='640p/yolo11n_640p/segmentation/run/train4/weights/best.pt'):
def run_yolo_segmentation(image, model_path='models/segmentation/small.pt'):
    """
    Run YOLO segmentation on an image and return a binary mask
    
    Args:
        image: numpy array (BGR format) - The input image
        model_path: str - Path to the YOLO model weights
    
    Returns:
        binary_mask: numpy array - Binary mask where 255 is gauze, 0 is background
    """
    try:
        # Load model
        model = YOLO(model_path)
        
        # Save input image temporarily (YOLO expects a path)
        temp_path = 'temp_input.jpg'
        cv2.imwrite(temp_path, image)
        
        # Run segmentation
        results = model.predict(temp_path)
        
        # Create binary mask from the first mask (assuming single object)
        if results[0].masks is not None:
            # Get mask data
            mask = results[0].masks.data[0].cpu().numpy()
            
            # Convert to binary mask (0 or 255)
            binary_mask = (mask > 0.5).astype(np.uint8) * 255
            
            # Clean up temp file
            os.remove(temp_path)
            
            return binary_mask
        
        return None
        
    except Exception as e:
        print(f"Error in segmentation: {e}")
        return None

def create_irregular_circle(center, radius, n_points=50, noise_level=0.03):
    """Create points for an irregular circle to simulate manual cutting"""
    theta = np.linspace(0, 2*np.pi, n_points)
    
    # Add noise to radius and theta for more natural look
    radius_noise = np.random.normal(0, noise_level * radius, n_points)
    theta_noise = np.random.normal(0, noise_level, n_points)
    
    r = radius + radius_noise
    theta_adjusted = theta + theta_noise
    
    # Calculate coordinates
    x = center[0] + r * np.cos(theta_adjusted)
    y = center[1] + r * np.sin(theta_adjusted)
    
    # Make coordinates into integers
    points = np.column_stack((x, y)).astype(np.int32)
    
    # Smooth the points using spline interpolation
    tck, u = splprep([points[:, 0], points[:, 1]], s=0, per=1)
    x_smooth, y_smooth = splev(np.linspace(0, 1, n_points*2), tck)
    
    return np.column_stack((x_smooth, y_smooth)).astype(np.int32)

def get_background_texture(img, mask, sample_size=100):
    """Get a sample of the background texture from the corners of the image"""
    h, w = img.shape[:2]
    texture = []
    
    # Sample from all four corners
    corners = [
        (0, 0, sample_size, sample_size),  # Top-left
        (w-sample_size, 0, w, sample_size),  # Top-right
        (0, h-sample_size, sample_size, h),  # Bottom-left
        (w-sample_size, h-sample_size, w, h)  # Bottom-right
    ]
    
    # Get samples from each corner where mask is 0
    for x1, y1, x2, y2 in corners:
        corner_region = img[y1:y2, x1:x2]
        corner_mask = mask[y1:y2, x1:x2]
        background_pixels = corner_region[corner_mask == 0]
        if len(background_pixels) > 0:
            texture.append(background_pixels)
    
    # Combine all samples
    if texture:
        return np.vstack(texture)
    return None

def create_textured_background(img_shape, texture_samples):
    """Create a background using the sampled texture"""
    if texture_samples is None or len(texture_samples) == 0:
        return np.full(img_shape, 128, dtype=np.uint8)
    
    h, w = img_shape[:2]
    
    # Create background by randomly sampling from texture
    indices = np.random.randint(0, len(texture_samples), size=(h, w))
    background = texture_samples[indices]
    
    return background.reshape(h, w, 3)

class ValidationGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Gauze Validation Tool")
        
        # Store parameters
        self.input_path = None
        self.current_image = None
        self.display_image = None
        self.inner_mask = None
        self.outer_mask = None
        self.center_point = None
        
        # Add lists to store the sorted contours
        self.inner_contour = None
        self.outer_contour = None

         # Add parameter variables
        self.radius_factor = tk.DoubleVar(value=7.0)  # Controls circle size
        self.noise_level = tk.DoubleVar(value=0.03)   # Controls edge irregularity
        self.n_points = tk.IntVar(value=50)           # Controls edge detail
        self.n_samples = tk.IntVar(value=10)  # Default 10 samples

        # Add parameter traces for live preview updates
        self.radius_factor.trace_add("write", self.update_preview)
        self.noise_level.trace_add("write", self.update_preview)
        self.n_points.trace_add("write", self.update_preview)

        # Add validation
        self.validate_cmd = self.root.register(self.validate_entry)
        self.radius_factor.trace_add("write", self.validate_radius)
        self.noise_level.trace_add("write", self.validate_noise)
        self.n_points.trace_add("write", self.validate_points)
        
        # Create main layout frames
        self.create_control_panel()
        self.create_image_panel()
        
        # Ensure output directories exist
        self.output_dir = os.path.join(os.getcwd(), 'output')
        self.analysis_dir = os.path.join(os.getcwd(), 'analysis_data')
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.analysis_dir, exist_ok=True)

    
    def create_image_panel(self):
        # Image panel on the right
        image_frame = ttk.Frame(self.root)
        image_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5, pady=5)
        
        # Canvas for image display with cursor change
        self.canvas = tk.Canvas(image_frame, cursor="cross")
        self.canvas.pack(expand=True, fill=tk.BOTH)
        # Add click binding
        self.canvas.bind("<Button-1>", self.on_canvas_click)

    def on_canvas_click(self, event):
        """Handle click on canvas to set center point"""
        if self.current_image is None:
            return
            
        self.center_point = (event.x, event.y)

        # Calculate current radius based on radius_factor
        h, w = self.current_image.shape[:2]
        radius = int(min(w, h) // self.radius_factor.get())
        
        # Create visualization of selected point
        viz_image = self.current_image.copy()
        cv2.circle(viz_image, self.center_point, 5, (0, 0, 255), -1)  # Red dot
        cv2.circle(viz_image, self.center_point, radius, (0, 0, 255), 2)  # Red circle
        self.display_opencv_image(viz_image)
        
        self.status_var.set(f"Center point set at ({event.x}, {event.y})")
        
        # Enable test button only if we have both circles analyzed and center point set
        if self.inner_mask is not None and self.outer_mask is not None:
            self.test_btn.config(state=tk.NORMAL)
    
    def load_image(self):
        self.input_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")]
        )
        
        if self.input_path:
            self.current_image = cv2.imread(self.input_path)
            if self.current_image is not None:
                self.display_opencv_image(self.current_image)
                self.status_var.set("Original gauze image loaded successfully")
            else:
                messagebox.showerror("Error", "Failed to load image")
    
    def display_opencv_image(self, image):
        # Convert from BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Convert to PhotoImage
        self.display_image = ImageTk.PhotoImage(image=Image.fromarray(image_rgb))
        
        # Update canvas size to match image
        self.canvas.config(width=image.shape[1], height=image.shape[0])
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.display_image)

    def get_circularity(self, contour):
        """
        Calculate circularity of a contour
        Circularity = 4π × area / (perimeter²)
        Perfect circle has circularity = 1.0
        """
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        if perimeter == 0:
            return 0
        circularity = 4 * np.pi * area / (perimeter * perimeter)
        return circularity

    def get_largest_circular_contours(self, contours, n=5, min_circularity=0.6):
        """
        Filter contours by circularity, then return the n largest ones
        """
        # Calculate circularity and area for each contour
        contour_info = []
        for contour in contours:
            area = cv2.contourArea(contour)
            # Only consider contours with meaningful area
            if area > 100:  # Minimum area threshold to filter out noise
                circularity = self.get_circularity(contour)
                if circularity >= min_circularity:  # Only keep circular contours
                    contour_info.append((contour, area, circularity))
        
        # Sort by area (descending) and take top n
        contour_info.sort(key=lambda x: x[1], reverse=True)
        
        # Return separate lists for contours and their properties
        filtered_contours = []
        areas = []
        circularities = []
        
        for cont, area, circ in contour_info[:n]:
            filtered_contours.append(cont)
            areas.append(area)
            circularities.append(circ)
        
        return filtered_contours, areas, circularities

    def analyze_circles(self):
        if self.current_image is None:
            messagebox.showerror("Error", "Please load an image first")
            return

        h, w = self.current_image.shape[:2]  # Get image dimensions
        
        # Convert to grayscale
        gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
        
        # Apply Gaussian adaptive thresholding
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            blockSize=21,
            C=2
        )
        
        # Find all contours including inner ones
        contours, hierarchy = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        
        # Get the largest circular contours
        filtered_contours, areas, circularities = self.get_largest_circular_contours(contours, n=5)
        
        if len(filtered_contours) < 2:
            messagebox.showerror("Error", "Could not detect both inner and outer circles")
            return
            
        # Sort contours by area - smaller one is inner, larger one is outer
        if areas[0] > areas[1]:
            self.inner_contour = filtered_contours[1]
            self.outer_contour = filtered_contours[0]
        else:
            self.inner_contour = filtered_contours[0]
            self.outer_contour = filtered_contours[1]
        
        # Create masks using the image dimensions
        self.inner_mask = np.zeros((h, w), dtype=np.uint8)
        self.outer_mask = np.zeros((h, w), dtype=np.uint8)
        
        # Fill the masks
        cv2.drawContours(self.inner_mask, [self.inner_contour], -1, 255, -1)
        cv2.drawContours(self.outer_mask, [self.outer_contour], -1, 255, -1)
        
        # Create visualization
        contour_viz = self.current_image.copy()
        
        # Draw inner contour in blue
        cv2.drawContours(contour_viz, [self.inner_contour], -1, (255, 0, 0), 2)
        # Draw outer contour in green
        cv2.drawContours(contour_viz, [self.outer_contour], -1, (0, 255, 0), 2)
        
        # Add labels
        M_inner = cv2.moments(self.inner_contour)
        M_outer = cv2.moments(self.outer_contour)
        
        if M_inner["m00"] != 0:
            cx = int(M_inner["m10"] / M_inner["m00"])
            cy = int(M_inner["m01"] / M_inner["m00"])
            cv2.putText(contour_viz, 'Inner', (cx-20, cy), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
            
        if M_outer["m00"] != 0:
            cx = int(M_outer["m10"] / M_outer["m00"])
            cy = int(M_outer["m01"] / M_outer["m00"])
            cv2.putText(contour_viz, 'Outer', (cx-20, cy), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Display the visualization
        self.display_opencv_image(contour_viz)
        
        # Update status with mask dimensions
        self.status_var.set(
            f"Masks created successfully\n"
            f"Dimensions: {w}x{h}\n"
            f"Inner mask pixels: {np.count_nonzero(self.inner_mask)}\n"
            f"Outer mask pixels: {np.count_nonzero(self.outer_mask)}"
        )
        
        # Update status with mask dimensions
        mm_per_pixel = self.calculate_mm_per_pixel()
        if mm_per_pixel is not None:
            self.status_var.set(
                f"{self.status_var.get()}\n"
                f"Conversion rate: {mm_per_pixel:.4f} mm/pixel"
            )
        

        # Don't enable test button immediately after analysis
        # Only enable if center point is also set
        if self.center_point is not None:
            self.test_btn.config(state=tk.NORMAL)

    def create_control_panel(self):
        # Control panel on the left
        control_frame = ttk.Frame(self.root, padding="5")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        # Load image button
        self.load_btn = ttk.Button(control_frame, text="Load Original Gauze", 
                                 command=self.load_image)
        self.load_btn.pack(fill=tk.X, pady=5)
        
        # Analyze circles button
        self.analyze_btn = ttk.Button(control_frame, text="Analyze Circles", 
                                    command=self.analyze_circles)
        self.analyze_btn.pack(fill=tk.X, pady=5)

        # Radius slider and entry
        radius_frame = ttk.Frame(control_frame)
        radius_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(radius_frame, text="Circle Size:").pack(anchor=tk.W)
        
        radius_control = ttk.Frame(radius_frame)
        radius_control.pack(fill=tk.X)
        radius_slider = ttk.Scale(radius_control, from_=3.0, to=20.0, 
                                variable=self.radius_factor, orient=tk.HORIZONTAL)
        radius_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        radius_entry = ttk.Entry(radius_control, width=5, 
                            textvariable=self.radius_factor,
                            validate="key", validatecommand=(self.validate_cmd, '%P'))
        radius_entry.pack(side=tk.RIGHT, padx=(5,0))
        
        # Noise slider and entry
        noise_frame = ttk.Frame(control_frame)
        noise_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(noise_frame, text="Edge Irregularity:").pack(anchor=tk.W)
        
        noise_control = ttk.Frame(noise_frame)
        noise_control.pack(fill=tk.X)
        noise_slider = ttk.Scale(noise_control, from_=0.0, to=0.1, 
                            variable=self.noise_level, orient=tk.HORIZONTAL)
        noise_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        noise_entry = ttk.Entry(noise_control, width=5, 
                            textvariable=self.noise_level,
                            validate="key", validatecommand=(self.validate_cmd, '%P'))
        noise_entry.pack(side=tk.RIGHT, padx=(5,0))
        
        # Detail slider and entry
        detail_frame = ttk.Frame(control_frame)
        detail_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(detail_frame, text="Edge Detail:").pack(anchor=tk.W)
        
        detail_control = ttk.Frame(detail_frame)
        detail_control.pack(fill=tk.X)
        detail_slider = ttk.Scale(detail_control, from_=20, to=100,
                                variable=self.n_points, orient=tk.HORIZONTAL)
        detail_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        detail_entry = ttk.Entry(detail_control, width=5, 
                            textvariable=self.n_points,
                            validate="key", validatecommand=(self.validate_cmd, '%P'))
        detail_entry.pack(side=tk.RIGHT, padx=(5,0))
            
        # Status bar
        self.status_var = tk.StringVar()
        self.status_bar = ttk.Label(control_frame, textvariable=self.status_var, 
                                  wraplength=200)
        self.status_bar.pack(fill=tk.X, pady=5)

        # Add Test Model button
        self.test_btn = ttk.Button(control_frame, text="Test Model", 
                                 command=self.prompt_test_model,
                                 state=tk.DISABLED)  # Enable after circle analysis
        self.test_btn.pack(fill=tk.X, pady=5)

        # Add Analyze Image button after Test Model button
        self.analyze_img_btn = ttk.Button(control_frame, text="Analyze Real Image", 
                                        command=self.analyze_real_image)
        self.analyze_img_btn.pack(fill=tk.X, pady=5)

    def validate_entry(self, value):
        """Validate entry input is numeric"""
        if value == "":
            return True
        try:
            float(value)
            return True
        except ValueError:
            return False
        
    def validate_radius(self, *args):
        """Keep radius within bounds"""
        try:
            value = self.radius_factor.get()
            if value < 3.0:
                self.radius_factor.set(3.0)
            elif value > 20.0:
                self.radius_factor.set(20.0)
        except tk.TclError:
            pass

    def validate_noise(self, *args):
        """Keep noise within bounds"""
        try:
            value = self.noise_level.get()
            if value < 0.0:
                self.noise_level.set(0.0)
            elif value > 0.1:
                self.noise_level.set(0.1)
        except tk.TclError:
            pass

    def validate_points(self, *args):
        """Keep points within bounds"""
        try:
            value = self.n_points.get()
            if value < 20:
                self.n_points.set(20)
            elif value > 100:
                self.n_points.set(100)
        except tk.TclError:
            pass

    def prompt_test_model(self):
        """Ask user if they want to test the model"""
        response = messagebox.askyesno("Test Model", 
                                     "Would you like to test the model's accuracy?")
        if response:
            self.get_sample_count()
        # else case left blank as requested


    def get_sample_count(self):
        """Prompt for number of samples"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Sample Count")
        dialog.geometry("300x150")
        
        ttk.Label(dialog, 
                text="How many synthetic samples should be generated?").pack(pady=10)
        
        # Create a local StringVar for the entry
        entry_var = tk.StringVar(value=str(self.n_samples.get()))
        entry = ttk.Entry(dialog, textvariable=entry_var)
        entry.pack(pady=10)
        
        def start_testing():
            try:
                n = int(entry_var.get())
                if n > 0:
                    self.n_samples.set(n)  # Update the main variable
                    dialog.destroy()
                    self.run_synthetic_tests(n)
                else:
                    messagebox.showerror("Error", "Please enter a positive number")
            except ValueError:
                messagebox.showerror("Error", "Please enter a valid integer")
        
        ttk.Button(dialog, text="Start Testing", command=start_testing).pack(pady=10)

    def run_synthetic_tests(self, n_samples):
        """Generate and analyze synthetic samples"""
        if self.center_point is None:
            messagebox.showerror("Error", "Please set a center point first")
            return

        # Get conversion rate
        mm_per_pixel = self.calculate_mm_per_pixel()
        if mm_per_pixel is None:
            mm_per_pixel = 0.37  # fallback value if calculation fails
        
        # Create timestamp for this test run
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create run-specific directories
        run_dir = os.path.join(self.output_dir, f'{timestamp}_run')
        original_dir = os.path.join(run_dir, 'original')
        mask_analysis_dir = os.path.join(run_dir, 'mask_analysis')
        seg_analysis_dir = os.path.join(run_dir, 'segmentation_analysis')
        xor_analysis_dir = os.path.join(run_dir, 'xor_analysis')
        strict_analysis_dir = os.path.join(run_dir, 'strict_analysis')
        
        for dir_path in [original_dir, mask_analysis_dir, seg_analysis_dir, 
                 xor_analysis_dir, strict_analysis_dir]:
            os.makedirs(dir_path, exist_ok=True)
        
        # Create CSV file for analysis data
        csv_path = os.path.join(self.analysis_dir, f'analysis_{timestamp}.csv')
        absolute_errors = []  # Store all absolute errors for later calculation
        analysis_mask_pixels = []  # Store analysis mask pixels for each sample
        
        # Process all samples first and collect data
        all_rows = []  # Store all rows to write at once
        all_rows.append([
            'Sample', 
            'Mask_Undercuts', 'Mask_Overcuts', 
            'Seg_Undercuts', 'Seg_Overcuts', 
            'Abs_Error',
            'XOR_Difference',
            'Strict_Difference'
        ])
        
        for i in range(n_samples):
            self.status_var.set(f"Processing sample {i+1} of {n_samples}")
            self.root.update()
            
            # Generate synthetic cut
            h, w = self.current_image.shape[:2]
            radius = int(min(w, h) // self.radius_factor.get())
            points = create_irregular_circle(
                self.center_point,
                radius,
                n_points=self.n_points.get(),
                noise_level=self.noise_level.get()
            )
            
            # Create mask for synthetic cut
            synthetic_mask = np.zeros((h, w), dtype=np.uint8)
            cv2.drawContours(synthetic_mask, [points], -1, 255, -1)
            
            # Create and save original cut image
            cut_image = self.process_image_with_parameters(points, visualization=False)
            original_path = os.path.join(original_dir, f'sample_{i+1}.jpg')
            cv2.imwrite(original_path, cut_image)
            
            # Mask analysis
            mask_undercuts, mask_overcuts = self.analyze_synthetic_cut(synthetic_mask)
            mask_total_pixels = np.count_nonzero(self.outer_mask) - np.count_nonzero(self.inner_mask)
            mask_error_pixels = np.count_nonzero(mask_undercuts) + np.count_nonzero(mask_overcuts)
            
            # Save mask analysis visualization
            mask_viz = self.create_analysis_visualization(cut_image, mask_undercuts, mask_overcuts)
            mask_viz_path = os.path.join(mask_analysis_dir, f'sample_{i+1}.jpg')
            cv2.imwrite(mask_viz_path, mask_viz)
            
            # Segmentation analysis
            seg_mask = run_yolo_segmentation(cut_image)
            if seg_mask is not None:
                seg_undercuts, seg_overcuts = self.analyze_synthetic_cut(seg_mask)
                seg_error_pixels = np.count_nonzero(seg_undercuts) + np.count_nonzero(seg_overcuts)
                
                # Calculate relative difference in under/overcuts between mask and segmentation
                mask_undercut_pixels = np.count_nonzero(mask_undercuts)
                mask_overcut_pixels = np.count_nonzero(mask_overcuts)
                seg_undercut_pixels = np.count_nonzero(seg_undercuts)
                seg_overcut_pixels = np.count_nonzero(seg_overcuts)
                
                # Find absolute difference in undercut and overcuts
                undercut_diff = abs(mask_undercut_pixels - seg_undercut_pixels)
                overcut_diff = abs(mask_overcut_pixels - seg_overcut_pixels) 
                
                # Total absolute difference
                absolute_error = undercut_diff + overcut_diff
                absolute_errors.append(absolute_error)
                
                # Store the number of pixels in the analysis mask
                analysis_mask_pixels.append(mask_undercut_pixels + mask_overcut_pixels)

                # Save segmentation analysis visualization
                seg_viz = self.create_analysis_visualization(cut_image, seg_undercuts, seg_overcuts)
                seg_viz_path = os.path.join(seg_analysis_dir, f'sample_{i+1}.jpg')
                cv2.imwrite(seg_viz_path, seg_viz)

                # Calculate XOR difference
                xor_diff = cv2.bitwise_xor(synthetic_mask, seg_mask)
                xor_diff_count = np.count_nonzero(xor_diff)
                
                # Create XOR visualization
                # xor_viz = cut_image.copy()
                xor_viz = mask_viz.copy()
                xor_viz[xor_diff > 0] = [0, 0, 0]  # Color differences in black
                xor_viz_path = os.path.join(xor_analysis_dir, f'sample_{i+1}.jpg')
                cv2.imwrite(xor_viz_path, xor_viz)

                # Calculate strict difference (excluding guide area)
                guide_area = cv2.bitwise_xor(self.outer_mask, self.inner_mask)  # Area between contours
                xor_diff = cv2.bitwise_xor(synthetic_mask, seg_mask)
                strict_diff = cv2.bitwise_and(xor_diff, cv2.bitwise_not(guide_area))
                strict_diff_count = np.count_nonzero(strict_diff)

                # Create strict difference visualization
                strict_viz = cut_image.copy()
                strict_viz[strict_diff > 0] = [0, 0, 0]  # Color differences in black
                strict_viz_path = os.path.join(strict_analysis_dir, f'sample_{i+1}.jpg')
                cv2.imwrite(strict_viz_path, strict_viz)

                # Collect row data
                all_rows.append([
                    i+1,
                    np.count_nonzero(mask_undercuts),
                    np.count_nonzero(mask_overcuts),
                    np.count_nonzero(seg_undercuts),
                    np.count_nonzero(seg_overcuts),
                    absolute_error,
                    xor_diff_count,
                    strict_diff_count
                ])
            else:
                # Handle failed segmentation
                all_rows.append([i+1, 0, 0, 0, 0, 0, 0, 0])
        
        # Calculate metrics
        if absolute_errors:  # Only calculate if we have data
            mae_pixels = np.mean(absolute_errors)
            
            # Convert MAE to mm²
            # Since absolute_errors is in pixels², we need to multiply by (mm/pixel)²
            mae_mm2 = mae_pixels * (mm_per_pixel ** 2)
            
            # Original MAPE (using area between masks)
            total_area = np.count_nonzero(self.outer_mask) - np.count_nonzero(self.inner_mask)
            mape_area = (mae_pixels / total_area) * 100
            
            # Alternative MAPE (using analysis mask pixels)
            mean_analysis_pixels = np.mean(analysis_mask_pixels)
            mape_analysis = (mae_pixels / mean_analysis_pixels) * 100
            
            # Add summary statistics to rows
            all_rows.append([])  # Empty row for spacing
            all_rows.append(['Metric', 'Value'])
            all_rows.append(['MAE (pixels)', mae_pixels])
            all_rows.append(['MAE (mm²)', mae_mm2])
            all_rows.append(['MAPE (% of mask area)', mape_area])
            all_rows.append(['MAPE (% of analysis mask)', mape_analysis])

            # Add XOR statistics
            data_rows = [row for row in all_rows[1:] if len(row) == 7 and isinstance(row[0], int)]
            if data_rows:
                mean_xor_diff = np.mean([row[6] for row in data_rows])
                xor_diff_mm2 = mean_xor_diff * (mm_per_pixel ** 2)
                
                # Add to summary statistics
                all_rows.append([])  # Empty row for spacing
                all_rows.append(['XOR Analysis'])
                all_rows.append(['Mean XOR Difference (pixels)', mean_xor_diff])
                all_rows.append(['Mean XOR Difference (mm²)', xor_diff_mm2])

            # Add strict difference statistics
            data_rows = [row for row in all_rows[1:] if len(row) == 8 and isinstance(row[0], int)]
            if data_rows:
                mean_strict_diff = np.mean([row[7] for row in data_rows])
                strict_diff_mm2 = mean_strict_diff * (mm_per_pixel ** 2)
                
                # Add to summary statistics
                all_rows.append([])  # Empty row for spacing
                all_rows.append(['Strict Difference Analysis'])
                all_rows.append(['Mean Strict Difference (pixels)', mean_strict_diff])
                all_rows.append(['Mean Strict Difference (mm²)', strict_diff_mm2])
                
        # Write everything to CSV at once
        with open(csv_path, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerows(all_rows)

        self.status_var.set(f"Testing complete!\nResults saved in analysis_{timestamp}.csv")

    def create_analysis_visualization(self, image, undercuts, overcuts):
        """Create visualization of analysis results"""
        viz = image.copy()
        
        # Color undercuts red
        viz[undercuts > 0] = [0, 0, 255]  # BGR format: Red
        
        # Color overcuts green
        viz[overcuts > 0] = [0, 255, 0]   # BGR format: Green
        
        return viz

    def analyze_synthetic_cut(self, synthetic_mask):
        """Analyze a synthetic cut against the ground truth masks"""
        # Find undercuts (cut inside inner contour)
        undercuts = cv2.bitwise_and(self.inner_mask, cv2.bitwise_not(synthetic_mask))
        
        # Find overcuts (cut outside outer contour)
        overcuts = cv2.bitwise_and(cv2.bitwise_not(self.outer_mask), synthetic_mask)
        
        return undercuts, overcuts
    
    def process_image_with_parameters(self, points, visualization=True):
        """Process the image with given cut points"""
        # Create a mask for the cut
        h, w = self.current_image.shape[:2]
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.drawContours(mask, [points], -1, 255, -1)
        
        # Get background texture
        texture_samples = get_background_texture(self.current_image, mask)
        
        # Create result image
        result = create_textured_background(self.current_image.shape, texture_samples)
        result[mask == 255] = self.current_image[mask == 255]
        
        if visualization:
            # Draw analysis visualization
            result_viz = result.copy()
            
            # Get undercuts and overcuts
            undercuts, overcuts = self.analyze_synthetic_cut(mask)
            
            # Color undercuts red
            result_viz[undercuts > 0] = [0, 0, 255]  # BGR format: Red
            
            # Color overcuts green
            result_viz[overcuts > 0] = [0, 255, 0]   # BGR format: Green
            
            # Draw the cut line in green (thin)
            cv2.drawContours(result_viz, [points], -1, (0, 255, 0), 1)  # BGR format: Green
            
            return result_viz
        else:
            # Return just the processed image without visualization
            return result
    
    def update_preview(self, *args):
        """Update the preview when parameters change"""
        if self.center_point is not None:
            h, w = self.current_image.shape[:2]
            radius = int(min(w, h) // self.radius_factor.get())
            
            viz_image = self.current_image.copy()
            cv2.circle(viz_image, self.center_point, 5, (0, 0, 255), -1)  # Red dot
            cv2.circle(viz_image, self.center_point, radius, (0, 0, 255), 2)  # Red circle
            self.display_opencv_image(viz_image)

    def analyze_real_image(self):
        """Load and analyze a real gauze image using the segmentation model"""
        # Check if inner and outer masks exist
        if self.inner_mask is None or self.outer_mask is None:
            messagebox.showerror("Error", "Please analyze circles first")
            return
            
        # Prompt for image selection
        image_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")]
        )
        
        if not image_path:
            return
            
        # Load the image
        image = cv2.imread(image_path)
        if image is None:
            messagebox.showerror("Error", "Failed to load image")
            return
            
        # Create timestamp for this analysis
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create analysis directories
        analysis_dir = os.path.join(self.output_dir, f'{timestamp}_analysis')
        os.makedirs(analysis_dir, exist_ok=True)
        
        # Save original image
        original_path = os.path.join(analysis_dir, 'original.jpg')
        cv2.imwrite(original_path, image)

        # Create and save contour visualization
        contour_viz = self.create_contour_visualization(image)
        contour_viz_path = os.path.join(analysis_dir, 'contours.jpg')
        cv2.imwrite(contour_viz_path, contour_viz)
        
        # Run segmentation
        seg_mask = run_yolo_segmentation(image)
        
        if seg_mask is None:
            messagebox.showerror("Error", "Segmentation failed")
            return

        # Analyze segmentation against ground truth masks
        undercuts, overcuts = self.analyze_synthetic_cut(seg_mask)
        
        # Calculate statistics
        total_pixels = np.count_nonzero(self.outer_mask) - np.count_nonzero(self.inner_mask)
        undercut_pixels = np.count_nonzero(undercuts)
        overcut_pixels = np.count_nonzero(overcuts)
        error_pixels = undercut_pixels + overcut_pixels
        accuracy = 1 - (error_pixels / total_pixels)
         

        # Get the mm per pixel conversion rate
        mm_per_pixel = self.calculate_mm_per_pixel()
        if mm_per_pixel is None:
            mm_per_pixel = 0.37  # fallback value
        error_mm2 = error_pixels * (mm_per_pixel ** 2)
        # Calculate radial analysis
        # Get contours from segmentation mask
        contours, _ = cv2.findContours(seg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            debug_viz = image.copy()
            cv2.drawContours(debug_viz, [largest_contour], -1, (0, 255, 0), 2)
            cv2.imwrite('debug_contour.jpg', debug_viz)
            
            # Get center from reference masks
            M = cv2.moments(self.inner_contour)
            if M["m00"] != 0:
                center_x = int(M["m10"] / M["m00"])
                center_y = int(M["m01"] / M["m00"])
                ref_center = (center_x, center_y)
                
                # Get reference radii
                inner_radius = 24.0 / mm_per_pixel  # Convert 24mm to pixels
                outer_radius = 25.5 / mm_per_pixel  # Convert 25.5mm to pixels

                # Create mask from contour
                mask = np.zeros(image.shape[:2], dtype=np.uint8)
                cv2.drawContours(mask, [largest_contour], -1, 255, -1)

                # Radial analysis
                debug_viz = image.copy()
                angles = np.linspace(0, 359.5, 720)  # 0.5 degree steps
                radii = []

                for angle_deg in angles:
                    angle_rad = np.radians(-angle_deg)
                    ray_direction = np.array([np.cos(angle_rad), np.sin(angle_rad)])
                    ray_points = np.array([
                        [center_x + i*ray_direction[0], center_y + i*ray_direction[1]] 
                        for i in range(1000)  # max_distance
                    ])

                    # Find intersection
                    for point in ray_points:
                        x, y = point.astype(int)
                        if x >= image.shape[1] or y >= image.shape[0] or y < 0:
                            break
                        if mask[y, x] == 0:
                            intersection = (int(x-1), int(y))
                            distance = np.sqrt((intersection[0] - center_x)**2 + (intersection[1] - center_y)**2)
                            radii.append(distance)
                            cv2.line(debug_viz, ref_center, intersection, (0, 255, 0), 1)
                            break

                cv2.circle(debug_viz, ref_center, 3, (0, 0, 255), -1)
                cv2.imwrite('debug_radial_analysis.jpg', debug_viz)

                # Convert to numpy array for calculations
                radii = np.array(radii)
                
                # Calculate deviations
                deviations_pixels = np.zeros_like(radii)
                undercut_mask = radii < inner_radius
                overcut_mask = radii > outer_radius
                deviations_pixels[undercut_mask] =  radii[undercut_mask] - inner_radius
                deviations_pixels[overcut_mask] =  radii[overcut_mask] - outer_radius

                # Convert to millimeters
                radii_mm = radii * mm_per_pixel
                inner_radius_mm = inner_radius * mm_per_pixel
                outer_radius_mm = outer_radius * mm_per_pixel
                deviations_mm = deviations_pixels * mm_per_pixel
                max_deviation = np.max(np.abs(deviations_mm))
                mean_deviation = np.mean(np.abs(deviations_mm))
                std_deviation = np.std(deviations_mm)

                # Create radius plot
                plt.figure(figsize=(12, 8))
                plt.plot(angles, radii_mm, 'k-', label='Measured Radius')
                plt.axhline(y=inner_radius_mm, color='gray', linestyle='--', label='Inner Boundary')
                plt.axhline(y=outer_radius_mm, color='gray', linestyle='--', label='Outer Boundary')
                plt.fill_between(angles, inner_radius_mm, outer_radius_mm, color='blue', alpha=0.2, label='Valid Region')
                plt.fill_between(angles, radii_mm, inner_radius_mm, where=radii_mm<inner_radius_mm, color='red', alpha=0.3, label='Undercuts')
                plt.fill_between(angles, radii_mm, outer_radius_mm, where=radii_mm>outer_radius_mm, color='green', alpha=0.3, label='Overcuts')
                plt.xlabel('Angle (degrees)')
                plt.ylabel('Distance from center (mm)')
                plt.title('Radial Analysis')
                plt.legend()
                plt.savefig(os.path.join(analysis_dir, 'radius_plot.png'))
                plt.close()

                # Create deviation plot
                plt.figure(figsize=(12, 8))
                plt.plot(angles, deviations_mm, 'k-', label='Deviation')
                plt.axhline(y=0, color='gray', linestyle='--')
                plt.fill_between(angles, deviations_mm, 0, where=deviations_mm<0, color='red', alpha=0.3, label='Undercuts')
                plt.fill_between(angles, deviations_mm, 0, where=deviations_mm>=0, color='green', alpha=0.3, label='Overcuts')
                plt.xlabel('Angle (degrees)')
                plt.ylabel('Deviation (mm)')
                plt.title('Cut Deviations')
                plt.legend()
                plt.savefig(os.path.join(analysis_dir, 'deviation_plot.png'))
                plt.close()
            
        
        # Create and save analysis visualization
        seg_viz = self.create_analysis_visualization(image, undercuts, overcuts)
        seg_viz_path = os.path.join(analysis_dir, 'analysis.jpg')
        cv2.imwrite(seg_viz_path, seg_viz)

        # Create a prompt asking which visualization to display
        response = messagebox.askyesno(
            "Visualization", 
            "Would you like to see the contour visualization?\n\n"
            "Yes = Show contours\n"
            "No = Show analysis results"
        )
        
        if response:
            self.display_opencv_image(contour_viz)
        else:
            self.display_opencv_image(seg_viz)
        
        # Save analysis results
        results_path = os.path.join(analysis_dir, 'analysis_results.txt')
        with open(results_path, 'w') as f:
            f.write(f"Analysis Results for {os.path.basename(image_path)}\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write(f"Image dimensions: {image.shape[1]}x{image.shape[0]}\n")
            f.write(f"Total valid area pixels: {total_pixels}\n")
            f.write(f"Undercut pixels: {undercut_pixels}\n")
            f.write(f"Overcut pixels: {overcut_pixels}\n")
            f.write(f"Total error pixels: {error_pixels}\n")
            f.write(f"Total error mm2: {error_mm2}\n")
            f.write(f"Accuracy: {accuracy:.2f}\n")
            if 'max_deviation' in locals():
                f.write(f"\nRadial Analysis Results:\n")
                f.write(f"Maximum deviation: {max_deviation:.2f} mm\n")
                f.write(f"Mean deviation: {mean_deviation:.2f} mm\n")
                f.write(f"Standard deviation: {std_deviation:.2f} mm\n")
        
        # Display results
        self.display_opencv_image(seg_viz)
        status_text = (
            f"Analysis complete!\n"
            f"Undercuts: {undercut_pixels} pixels\n"
            f"Overcuts: {overcut_pixels} pixels\n"
            f"Accuracy: {accuracy:.2f}\n"
        )
        if 'max_deviation' in locals():
            status_text += (
                f"Max Deviation: {max_deviation:.2f} mm\n"
                f"Mean Deviation: {mean_deviation:.2f} mm\n"
            )
        status_text += f"Results saved in {analysis_dir}"
        
        self.status_var.set(status_text)

    def create_contour_visualization(self, image):
        """Create a visualization showing inner and outer contours"""
        viz = image.copy()
        
        # Draw inner contour in blue
        cv2.drawContours(viz, [self.inner_contour], -1, (255, 0, 0), 2)
        
        # Draw outer contour in green
        cv2.drawContours(viz, [self.outer_contour], -1, (0, 255, 0), 2)
        
        # Add labels
        M_inner = cv2.moments(self.inner_contour)
        M_outer = cv2.moments(self.outer_contour)
        
        if M_inner["m00"] != 0:
            cx = int(M_inner["m10"] / M_inner["m00"])
            cy = int(M_inner["m01"] / M_inner["m00"])
            cv2.putText(viz, 'Inner', (cx-20, cy), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
            
        if M_outer["m00"] != 0:
            cx = int(M_outer["m10"] / M_outer["m00"])
            cy = int(M_outer["m01"] / M_outer["m00"])
            cv2.putText(viz, 'Outer', (cx-20, cy), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        return viz

    def create_segmentation_visualization(self, image, mask):
        """Create a visualization of the segmentation results"""
        viz = image.copy()
        
        # Create a semi-transparent overlay
        overlay = np.zeros_like(viz)
        overlay[mask > 0] = [0, 255, 0]  # Green overlay for segmented areas
        
        # Blend the overlay with the original image
        alpha = 0.3  # Transparency factor
        viz = cv2.addWeighted(overlay, alpha, viz, 1 - alpha, 0)
        
        # Draw contours around segmented areas
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(viz, contours, -1, (0, 255, 0), 2)  # Green contour lines
        
        return viz
    
    def calculate_mm_per_pixel(self):
        """
        Calculate mm/pixel conversion rate using inner contour measurements.
        Known diameter is 48mm (4.8cm)
        Measures just inside the inner contour line
        
        Returns:
            float: conversion rate in mm/pixel
        """
        if self.inner_contour is None or self.outer_contour is None:
            return None
            
        # Create visualization image
        viz_image = self.current_image.copy()
        
        # Draw both contours
        cv2.drawContours(viz_image, [self.outer_contour], -1, (0, 255, 0), 1)  # Green for outer
        cv2.drawContours(viz_image, [self.inner_contour], -1, (255, 0, 0), 1)  # Blue for inner
        
        # Create binary mask for inner contour
        inner_mask = np.zeros(viz_image.shape[:2], dtype=np.uint8)
        cv2.drawContours(inner_mask, [self.inner_contour], -1, 255, -1)
        
        # Get bounding box and center
        x, y, w, h = cv2.boundingRect(self.inner_contour)
        center_x = x + w//2
        center_y = y + h//2
        
        # Find inner edge for horizontal line
        horizontal_points = []
        row = inner_mask[center_y, :]
        changes = np.where(np.diff(row) != 0)[0]
        if len(changes) >= 2:
            # Add 1 to left edge and subtract 1 from right edge to measure inside the line
            left_x = changes[0] + 2
            right_x = changes[-1] - 1
            horizontal_points = [(left_x, center_y), (right_x, center_y)]
            horizontal_diam = right_x - left_x
        else:
            horizontal_diam = w - 4  # fallback with adjustment
            horizontal_points = [(x + 2, center_y), (x + w - 2, center_y)]

        # Find inner edge for vertical line
        vertical_points = []
        col = inner_mask[:, center_x]
        changes = np.where(np.diff(col) != 0)[0]
        if len(changes) >= 2:
            # Add 1 to top edge and subtract 1 from bottom edge to measure inside the line
            top_y = changes[0] + 2
            bottom_y = changes[-1] - 1
            vertical_points = [(center_x, top_y), (center_x, bottom_y)]
            vertical_diam = bottom_y - top_y
        else:
            vertical_diam = h - 4  # fallback with adjustment
            vertical_points = [(center_x, y + 2), (center_x, y + h - 2)]
        
        # Draw diameters
        if horizontal_points:
            cv2.line(viz_image, horizontal_points[0], horizontal_points[1], (0, 165, 255), 2)  # Orange
            cv2.putText(viz_image, f'H: {horizontal_diam}px', 
                    (horizontal_points[0][0], horizontal_points[0][1] - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 2)
        
        if vertical_points:
            cv2.line(viz_image, vertical_points[0], vertical_points[1], (255, 0, 255), 2)  # Purple
            cv2.putText(viz_image, f'V: {vertical_diam}px', 
                    (vertical_points[0][0] + 10, vertical_points[0][1]), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 255), 2)
        
        # Calculate average diameter in pixels
        avg_diameter_pixels = (horizontal_diam + vertical_diam) / 2
        
        # Known diameter in millimeters
        known_diameter_mm = 48.0  # 4.8 cm = 48 mm
        
        # Calculate conversion rate
        mm_per_pixel = known_diameter_mm / avg_diameter_pixels
        
        # Add text with measurements to image
        text_y = viz_image.shape[0] - 60  # Position from bottom
        cv2.putText(viz_image, 
                    f'Diameters - H: {horizontal_diam:.1f}px, V: {vertical_diam:.1f}px', 
                    (10, text_y), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(viz_image, 
                    f'Average: {avg_diameter_pixels:.1f}px = 48mm', 
                    (10, text_y + 20), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(viz_image, 
                    f'Conversion: {mm_per_pixel:.4f} mm/pixel', 
                    (10, text_y + 40), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Display the visualization
        self.display_opencv_image(viz_image)
        
        # Print measurements for verification
        print(f"Diameter measurements (pixels):")
        print(f"  Horizontal: {horizontal_diam:.2f}")
        print(f"  Vertical: {vertical_diam:.2f}")
        print(f"  Average: {avg_diameter_pixels:.2f}")
        print(f"Conversion rate: {mm_per_pixel:.4f} mm/pixel")
        
        return mm_per_pixel

def main():
    #start GUI
    root = tk.Tk()
    app = ValidationGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
    
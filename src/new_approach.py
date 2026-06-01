import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import cv2
import numpy as np
from scipy.interpolate import splprep, splev

def create_irregular_circle(inner_contour, outer_contour, n_points=50, noise_level=0.03):
    """
    Create points for an irregular circle based on inner and outer contours
    
    Parameters:
    inner_contour: np.array - points of the inner contour
    outer_contour: np.array - points of the outer contour
    n_points: int - number of points to generate
    noise_level: float - amount of noise to add for irregularity
    
    Returns:
    np.array - points of the irregular circle
    """
    # Calculate centers of both contours
    M_inner = cv2.moments(inner_contour)
    M_outer = cv2.moments(outer_contour)
    
    cx_inner = int(M_inner["m10"] / M_inner["m00"])
    cy_inner = int(M_inner["m01"] / M_inner["m00"])
    cx_outer = int(M_outer["m10"] / M_outer["m00"])
    cy_outer = int(M_outer["m01"] / M_outer["m00"])
    
    # Calculate average radius for both contours
    inner_distances = np.sqrt(np.sum((inner_contour[:, 0, :] - 
                                    np.array([cx_inner, cy_inner])) ** 2, axis=1))
    outer_distances = np.sqrt(np.sum((outer_contour[:, 0, :] - 
                                    np.array([cx_outer, cy_outer])) ** 2, axis=1))
    
    inner_radius = np.mean(inner_distances)
    outer_radius = np.mean(outer_distances)
    
    # Calculate target radius (halfway between inner and outer)
    target_radius = (inner_radius + outer_radius) / 2
    
    # Resample inner contour to n_points using interpolation
    # Convert inner contour to a form suitable for splprep
    inner_points = inner_contour[:, 0, :]
    
    # Close the contour by adding the first point at the end
    inner_points = np.vstack([inner_points, inner_points[0]])
    
    # Perform spline interpolation
    tck, u = splprep([inner_points[:, 0], inner_points[:, 1]], s=0, per=1)
    u_new = np.linspace(0, 1, n_points)
    x_new, y_new = splev(u_new, tck)
    
    # Calculate scaling factor for each point to reach target radius
    points = np.column_stack([x_new, y_new])
    vectors = points - np.array([cx_inner, cy_inner])
    current_radii = np.sqrt(np.sum(vectors ** 2, axis=1))
    scale_factors = target_radius / current_radii
    
    # Scale points to target radius
    scaled_points = np.array([cx_inner, cy_inner]) + vectors * scale_factors[:, np.newaxis]
    
    if noise_level > 0:
        # Add noise to the scaled points
        noise = np.random.normal(0, noise_level * target_radius, (n_points, 2))
        scaled_points += noise
        
        # Smooth the noisy points using spline interpolation
        tck, u = splprep([scaled_points[:, 0], scaled_points[:, 1]], s=0, per=1)
        u_smooth = np.linspace(0, 1, n_points)
        x_smooth, y_smooth = splev(u_smooth, tck)
        scaled_points = np.column_stack((x_smooth, y_smooth))
    
    return scaled_points.astype(np.int32)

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


class CircleCutterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Circle Cutter")
        
        # Store parameters
        self.center_point = None
        self.input_path = None
        self.output_path = None
        self.current_image = None
        self.display_image = None
        self.preview_window = None
        self.show_cut_preview = False
        self.current_cut_mask = None
        
        # Default parameters
        self.radius_factor = tk.DoubleVar(value=7.0)  # Divide by this to get radius
        self.noise_level = tk.DoubleVar(value=0.03)
        self.n_points = tk.IntVar(value=50)
        
        # Create main layout frames
        self.create_control_panel()
        self.create_image_panel()

        # Add validation for entry boxes
        self.validate_cmd = self.root.register(self.validate_entry)
        self.radius_factor.trace_add("write", self.validate_radius)
        self.noise_level.trace_add("write", self.validate_noise)
        self.n_points.trace_add("write", self.validate_points)
    
    def create_control_panel(self):
        # Control panel on the left
        control_frame = ttk.Frame(self.root, padding="5")
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        # Load image button
        self.load_btn = ttk.Button(control_frame, text="Load Image", command=self.load_image)
        self.load_btn.pack(fill=tk.X, pady=5)
        
        # Preview cut button
        self.preview_cut_btn = ttk.Button(control_frame, text="Preview Cut", 
                                        command=self.toggle_cut_preview,
                                        state=tk.DISABLED)
        self.preview_cut_btn.pack(fill=tk.X, pady=5)
        
        # Radius slider and entry
        radius_frame = ttk.Frame(control_frame)
        radius_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(radius_frame, text="Circle Size:").pack(anchor=tk.W)
        
        radius_control = ttk.Frame(radius_frame)
        radius_control.pack(fill=tk.X)
        radius_slider = ttk.Scale(radius_control, from_=3.0, to=20.0, 
                                variable=self.radius_factor, orient=tk.HORIZONTAL,
                                command=self.update_preview)
        radius_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        radius_entry = ttk.Entry(radius_control, width=5, 
                            textvariable=self.radius_factor)
        radius_entry.pack(side=tk.RIGHT, padx=(5,0))
        
        # Noise slider and entry
        noise_frame = ttk.Frame(control_frame)
        noise_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(noise_frame, text="Edge Irregularity:").pack(anchor=tk.W)
        
        noise_control = ttk.Frame(noise_frame)
        noise_control.pack(fill=tk.X)
        noise_slider = ttk.Scale(noise_control, from_=0.0, to=0.1, 
                            variable=self.noise_level, orient=tk.HORIZONTAL,
                            command=self.update_preview)
        noise_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        noise_entry = ttk.Entry(noise_control, width=5, 
                            textvariable=self.noise_level)
        noise_entry.pack(side=tk.RIGHT, padx=(5,0))
        
        # Detail slider and entry
        detail_frame = ttk.Frame(control_frame)
        detail_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Label(detail_frame, text="Edge Detail:").pack(anchor=tk.W)
        
        detail_control = ttk.Frame(detail_frame)
        detail_control.pack(fill=tk.X)
        detail_slider = ttk.Scale(detail_control, from_=20, to=100,
                                variable=self.n_points, orient=tk.HORIZONTAL,
                                command=self.update_preview)
        detail_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)
        detail_entry = ttk.Entry(detail_control, width=5, 
                            textvariable=self.n_points)
        detail_entry.pack(side=tk.RIGHT, padx=(5,0))
        
        # Analysis button
        self.analysis_btn = ttk.Button(control_frame, text="Analyze Cut", 
                                     command=self.analyze_cut, state=tk.DISABLED)
        self.analysis_btn.pack(fill=tk.X, pady=(5,5))
        
        # Process button
        self.process_btn = ttk.Button(control_frame, text="Save Image", 
                                    command=self.save_image, state=tk.DISABLED)
        self.process_btn.pack(fill=tk.X, pady=(20,5))
        
        # Status bar
        self.status_var = tk.StringVar()
        self.status_bar = ttk.Label(control_frame, textvariable=self.status_var, 
                                wraplength=200)
        self.status_bar.pack(fill=tk.X, pady=5)
    
    def create_image_panel(self):
        # Image panel on the right
        image_frame = ttk.Frame(self.root)
        image_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5, pady=5)
        
        # Canvas for image display
        self.canvas = tk.Canvas(image_frame, cursor="cross")
        self.canvas.pack(expand=True, fill=tk.BOTH)
        # self.canvas.bind("<Button-1>", self.on_canvas_click)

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
    
    def display_opencv_image(self, image, draw_preview=True):
        display_image = image.copy()
        
        if draw_preview:
            # Get contours from image
            gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
            binary = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV,
                blockSize=21, C=2
            )
            
            contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            filtered_contours, areas, _ = self.get_largest_circular_contours(contours, n=5)
            
            if len(filtered_contours) >= 2:
                # Sort contours by area
                inner_contour = filtered_contours[1] if areas[0] > areas[1] else filtered_contours[0]
                outer_contour = filtered_contours[0] if areas[0] > areas[1] else filtered_contours[1]
                
                points = create_irregular_circle(
                    inner_contour,
                    outer_contour,
                    n_points=self.n_points.get(),
                    noise_level=0 if not self.show_cut_preview else self.noise_level.get()
                )
                cv2.drawContours(display_image, [points], -1, (0, 0, 255), 2)

                # Create and store the mask when previewing
                if self.show_cut_preview:
                    mask = np.zeros_like(self.current_image[:,:,0], dtype=np.uint8)
                    cv2.drawContours(mask, [points], -1, (255), -1)
                    self.current_cut_mask = mask

        # Convert from BGR to RGB
        image_rgb = cv2.cvtColor(display_image, cv2.COLOR_BGR2RGB)
        
        # Convert to PhotoImage
        self.display_image = ImageTk.PhotoImage(image=Image.fromarray(image_rgb))
        
        # Update canvas size to match image
        self.canvas.config(width=image.shape[1], height=image.shape[0])
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.display_image)
            
    def on_canvas_click(self, event):
        if self.current_image is None:
            return
            
        self.center_point = (event.x, event.y)
        self.show_cut_preview = False
        self.update_preview()
        self.preview_cut_btn.config(state=tk.NORMAL)
        self.process_btn.config(state=tk.NORMAL)
        self.analysis_btn.config(state=tk.NORMAL)
        self.status_var.set(f"Center point set at ({event.x}, {event.y})")
    
    def toggle_cut_preview(self):
        if self.center_point is None:
            return
        
        self.show_cut_preview = not self.show_cut_preview
        self.preview_cut_btn.config(text="Hide Cut Preview" if self.show_cut_preview else "Preview Cut")
        self.update_preview()
    
    def update_preview(self, *args):
        if self.current_image is None or self.center_point is None:
            return
            
        self.display_opencv_image(self.current_image)
    
    def save_image(self):
        if self.center_point is None:
            messagebox.showerror("Error", "Please select a center point first")
            return
            
        self.output_path = filedialog.asksaveasfilename(
            defaultextension=".jpg",
            filetypes=[("JPEG files", "*.jpg"), ("All files", "*.*")]
        )
        
        if self.output_path:
            try:
                result = self.process_image_with_parameters()
                cv2.imwrite(self.output_path, result)
                self.status_var.set("Image saved successfully!")
                messagebox.showinfo("Success", "Image saved successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save image: {str(e)}")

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

    def find_line_tolerance_zone(self, image):
        """
        Find the tolerance zone around the circle line using adaptive thresholding.
        Returns a mask where the acceptable cutting zone is marked.
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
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
        filtered_contours, _, _ = self.get_largest_circular_contours(contours, n=5)
        
        # Create mask for the tolerance zone
        h, w = image.shape[:2]
        tolerance_mask = np.zeros((h, w), dtype=np.uint8)
        
        if filtered_contours:  # Check if any circular contours were found
            cv2.drawContours(tolerance_mask, filtered_contours, -1, 255, -1)
        
        return tolerance_mask

    def debug_line_detection(self, image):
        """
        Show each step of the line detection process using adaptive thresholding
        Returns a composite image showing only the largest circular contours
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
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
        
        # Create contour visualization
        contour_viz = image.copy()
        # Draw each of the largest circular contours in a different color
        colors = [(0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255)]
        
        for i, contour in enumerate(filtered_contours):
            cv2.drawContours(contour_viz, [contour], -1, colors[i], 2)
            # Add contour information text
            M = cv2.moments(contour)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                # Display both area and circularity
                cv2.putText(contour_viz, f'Area: {int(areas[i])}', (cx-20, cy), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, colors[i], 1)
                cv2.putText(contour_viz, f'Circ: {circularities[i]:.2f}', (cx-20, cy+20), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, colors[i], 1)
        
        # Create tolerance mask
        h, w = image.shape[:2]
        tolerance_mask = np.zeros((h, w), dtype=np.uint8)
        if filtered_contours:  # Check if any circular contours were found
            cv2.drawContours(tolerance_mask, filtered_contours, -1, 255, -1)
        
        # Create visualization grid
        viz_height = h * 2
        viz_width = w * 2
        visualization = np.zeros((viz_height, viz_width, 3), dtype=np.uint8)
        
        # Convert grayscale images to BGR for visualization
        gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        binary_bgr = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
        mask_bgr = cv2.cvtColor(tolerance_mask, cv2.COLOR_GRAY2BGR)
        
        # Place images in grid
        visualization[0:h, 0:w] = image  # Original
        visualization[0:h, w:2*w] = gray_bgr  # Grayscale
        visualization[h:2*h, 0:w] = binary_bgr  # Binary
        visualization[h:2*h, w:2*w] = contour_viz  # Contour visualization
        
        # Add labels
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        font_color = (255, 255, 255)
        font_thickness = 1
        
        labels = ['Original', 'Grayscale', 'Adaptive Threshold', 'Circular Contours']
        positions = [(10, 20), (w+10, 20), (10, h+20), (w+10, h+20)]
        
        for label, pos in zip(labels, positions):
            cv2.putText(visualization, label, pos, font, font_scale, font_color, font_thickness)
        
        return visualization

    def process_image_with_parameters(self, points=None):
        """Process the image with current parameters and return the result"""
        h, w = self.current_image.shape[:2]
        
        # Create a mask with irregular circle using image dimensions
        mask = np.zeros_like(self.current_image[:,:,0], dtype=np.uint8)
        
        if points is None:
            # Get contours from image
            gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
            binary = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY_INV,
                blockSize=21, C=2
            )
            
            contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            filtered_contours, areas, _ = self.get_largest_circular_contours(contours, n=5)
            
            if len(filtered_contours) >= 2:
                # Sort contours by area
                inner_contour = filtered_contours[1] if areas[0] > areas[1] else filtered_contours[0]
                outer_contour = filtered_contours[0] if areas[0] > areas[1] else filtered_contours[1]
                
                points = create_irregular_circle(
                    inner_contour,
                    outer_contour,
                    n_points=self.n_points.get(),
                    noise_level=self.noise_level.get()
                )
            else:
                messagebox.showerror("Error", "Could not detect inner and outer contours")
                return None
        
        cv2.drawContours(mask, [points], -1, (255), -1)
        
        # Store the mask
        self.current_cut_mask = mask
        
        # Get background texture
        texture_samples = get_background_texture(self.current_image, mask)
        
        # Create result
        result = create_textured_background(self.current_image.shape, texture_samples)
        result[mask == 255] = self.current_image[mask == 255]
        
        return result

    def analyze_cut(self):
        """
        Perform analysis of the actual cut compared to the detected circle contours
        """
        if self.center_point is None or self.current_cut_mask is None:
            messagebox.showerror("Error", "Please preview a cut first")
            return
            
        # Use the original image for dimensions
        h, w = self.current_image.shape[:2]
        
        # Get the circular contours from the original image
        gray = cv2.cvtColor(self.current_image, cv2.COLOR_BGR2GRAY)
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            blockSize=21,
            C=2
        )
        
        # Find all contours including inner ones
        contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        
        # Get the largest circular contours
        filtered_contours, areas, _ = self.get_largest_circular_contours(contours, n=5)
        
        if len(filtered_contours) < 2:
            messagebox.showerror("Error", "Could not detect inner and outer circle contours")
            return
            
        # Sort contours by area - smaller one is inner, larger one is outer
        inner_contour = filtered_contours[1] if areas[0] > areas[1] else filtered_contours[0]
        outer_contour = filtered_contours[0] if areas[0] > areas[1] else filtered_contours[1]
        
        # Create masks using the original image dimensions
        inner_mask = np.zeros_like(self.current_image[:,:,0], dtype=np.uint8)
        outer_mask = np.zeros_like(self.current_image[:,:,0], dtype=np.uint8)
        
        cv2.drawContours(inner_mask, [inner_contour], -1, 255, -1)
        cv2.drawContours(outer_mask, [outer_contour], -1, 255, -1)
        
        # Find undercuts and overcuts using the stored cut mask
        undercuts = cv2.bitwise_and(inner_mask, cv2.bitwise_not(self.current_cut_mask))
        overcuts = cv2.bitwise_and(cv2.bitwise_not(outer_mask), self.current_cut_mask)
        
        undercut_count = np.count_nonzero(undercuts)
        overcut_count = np.count_nonzero(overcuts)
        
        # Create visualization of cuts
        cut_analysis = self.current_image.copy()
        cut_analysis[undercuts > 0] = [0, 0, 255]  # Red for undercuts
        cut_analysis[overcuts > 0] = [255, 0, 0]   # Blue for overcuts
        
        # Draw the detected contours for reference
        cv2.drawContours(cut_analysis, [inner_contour], -1, (0, 255, 0), 1)  # Green
        cv2.drawContours(cut_analysis, [outer_contour], -1, (0, 255, 0), 1)  # Green

        # Calculate and draw center of inner contour
        M = cv2.moments(inner_contour)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
            cv2.circle(cut_analysis, (cx, cy), 5, (255, 255, 0), -1)  # Yellow dot
            cv2.putText(cut_analysis, f'Center: ({cx}, {cy})', (cx+10, cy), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        # Create separate window for cut analysis
        analysis_window = tk.Toplevel(self.root)
        analysis_window.title("Cut Analysis")
        
        # Convert cut analysis to PhotoImage
        cut_analysis_rgb = cv2.cvtColor(cut_analysis, cv2.COLOR_BGR2RGB)
        analysis_image = ImageTk.PhotoImage(image=Image.fromarray(cut_analysis_rgb))
        
        # Create canvas for cut analysis
        analysis_canvas = tk.Canvas(analysis_window, width=w, height=h)
        analysis_canvas.pack()
        analysis_canvas.create_image(0, 0, anchor=tk.NW, image=analysis_image)
        analysis_canvas.image = analysis_image  # Keep a reference
        
        # Create debug visualization
        debug_viz = self.debug_line_detection(self.current_image)
        
        # Display debug visualization
        debug_window = tk.Toplevel(self.root)
        debug_window.title("Line Detection Debug")
        
        # Convert OpenCV image to PhotoImage
        debug_viz_rgb = cv2.cvtColor(debug_viz, cv2.COLOR_BGR2RGB)
        debug_image = ImageTk.PhotoImage(image=Image.fromarray(debug_viz_rgb))
        
        # Create canvas and display image
        canvas = tk.Canvas(debug_window, width=debug_viz.shape[1], height=debug_viz.shape[0])
        canvas.pack()
        canvas.create_image(0, 0, anchor=tk.NW, image=debug_image)
        canvas.image = debug_image  # Keep a reference
        
        # Update status with analysis results
        self.status_var.set(
            f"Analysis complete\n"
            f"Undercuts (red): {undercut_count} pixels\n"
            f"Overcuts (blue): {overcut_count} pixels"
        )

    def analyze_circle_match(self, template_mask, cut_mask, tolerance_mask):
        """
        Analyze how well the cut circle matches the template circle, considering
        the line tolerance zone as acceptable.
        """
        # Convert masks to uint8
        template_mask = template_mask.astype(np.uint8) * 255
        cut_mask = cut_mask.astype(np.uint8) * 255
        
        # Areas where the cut differs from the template
        difference = cv2.bitwise_xor(template_mask, cut_mask)
        
        # Remove the tolerance zone from the difference
        difference = cv2.bitwise_and(difference, cv2.bitwise_not(tolerance_mask))
        
        # Find undercuts (inside the perfect circle)
        undercuts = cv2.bitwise_and(
            template_mask,
            cv2.bitwise_and(difference, cv2.bitwise_not(cut_mask))
        )
        
        # Find overcuts (outside the perfect circle)
        overcuts = cv2.bitwise_and(
            cv2.bitwise_not(template_mask),
            cv2.bitwise_and(difference, cut_mask)
        )
        
        # Count pixels
        undercut_pixels = np.count_nonzero(undercuts)
        overcut_pixels = np.count_nonzero(overcuts)
        
        return undercuts, overcuts, undercut_pixels, overcut_pixels
    
    def find_center_from_contours(self, image):
        """Find the center point from detected circular contours"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        binary = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            blockSize=21, C=2
        )
        
        contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        filtered_contours, _, _ = self.get_largest_circular_contours(contours, n=5)
        
        if not filtered_contours:
            return None
            
        # Use inner contour (second largest)
        if len(filtered_contours) >= 2:
            inner_contour = filtered_contours[1]
        else:
            inner_contour = filtered_contours[0]
        
        M = cv2.moments(inner_contour)
        if M["m00"] != 0:
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
            return (cx, cy)
        return None

    def load_image(self):
        self.input_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff")]
        )
        
        if self.input_path:
            self.current_image = cv2.imread(self.input_path)
            if self.current_image is not None:
                self.center_point = self.find_center_from_contours(self.current_image)
                if self.center_point:
                    self.display_opencv_image(self.current_image)
                    self.status_var.set(f"Center point automatically set at {self.center_point}")
                    self.preview_cut_btn.config(state=tk.NORMAL)
                    self.process_btn.config(state=tk.NORMAL)
                    self.analysis_btn.config(state=tk.NORMAL)
                else:
                    self.status_var.set("Failed to detect circular contours")
                    self.preview_cut_btn.config(state=tk.DISABLED)
                    self.process_btn.config(state=tk.DISABLED)
                    self.analysis_btn.config(state=tk.DISABLED)
            else:
                messagebox.showerror("Error", "Failed to load image")

    

def main():
    root = tk.Tk()
    app = CircleCutterGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
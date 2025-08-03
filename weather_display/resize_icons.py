from PIL import Image
import os
import numpy as np
# Set your icon folder path and desired output size
input_folder = "icons"
output_folder = "resized"
size = (16, 16)

os.makedirs(output_folder, exist_ok=True)


for filename in os.listdir(input_folder):
    if filename.lower().endswith((".png", ".jpg", ".jpeg", ".pbm")):
        img_path = os.path.join(input_folder, filename)
        img = Image.open(img_path).convert("1")  # 1-bit pixels, black and white
        img = img.resize(size, Image.LANCZOS)

        output_path = os.path.join(output_folder, os.path.splitext(filename)[0] + ".pbm")
        with open(output_path, "wb") as f:
            img.save(f, format="PPM")  # Forces P4 if mode is 1 and output is binary PBM
        print(f"Saved binary PBM: {output_path}")

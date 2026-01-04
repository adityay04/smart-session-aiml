import base64
import cv2
import numpy as np

def decode_base64_image(base64_str: str):
    try:
        image_bytes = base64.b64decode(base64_str)
    except Exception:
        raise ValueError("Invalid base64")

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid image data")

    return image

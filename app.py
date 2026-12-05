
import streamlit as st
import numpy as np
import hashlib
from PIL import Image, ImageDraw
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(
    page_title="Plot Digitizer",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Plot Digitizer")
st.caption("Transform graph images into accurate, usable data.")

# Session state
defaults = {
    "calibration": [],
    "last_click": None,
    "selected_point": None,
    "image_id": None,
    "revision": 0
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Image upload
st.header("Step 1: Upload your graph")

uploaded_file = st.file_uploader(
    "Choose an image of your graph",
    type=["png", "jpg", "jpeg", "gif", "tiff", "tif"]
)

if uploaded_file is None:
    st.info("Upload a graph image to get started.")
    st.stop()

try:
    image = Image.open(uploaded_file).convert("RGB")
except Exception:
    st.error("Unable to open this image.")
    st.stop()

image_id = hashlib.sha256(uploaded_file.getvalue()).hexdigest()

# Reset when a different image is uploaded
if st.session_state.image_id != image_id:
    st.session_state.image_id = image_id
    st.session_state.calibration = []
    st.session_state.last_click = None
    st.session_state.selected_point = None
    st.session_state.revision += 1

# Resize image for a consistent display
width = min(650, image.width * 2)
height = round(image.height * width / image.width)

image = image.resize(
    (width, height),
    Image.Resampling.LANCZOS
)

st.success("Image uploaded successfully!")

# Axis settings
st.header("Step 2: Configure your axes")

col1, col2 = st.columns(2)

with col1:
    x_label = st.text_input("X-axis label", "X")
    x_scale = st.selectbox(
        "X-axis scale",
        ["Linear", "Logarithmic"]
    )
    x_min = st.number_input("X starting value", value=0.0)
    x_max = st.number_input("X reference value", value=10.0)

with col2:
    y_label = st.text_input("Y-axis label", "Y")
    y_scale = st.selectbox(
        "Y-axis scale",
        ["Linear", "Logarithmic"]
    )
    y_min = st.number_input("Y starting value", value=0.0)
    y_max = st.number_input("Y reference value", value=10.0)

# Validate axis values
if x_min == x_max or y_min == y_max:
    st.error("Starting and reference values must be different.")
    st.stop()

if x_scale == "Logarithmic" and min(x_min, x_max) <= 0:
    st.error("Logarithmic X values must be positive.")
    st.stop()

if y_scale == "Logarithmic" and min(y_min, y_max) <= 0:
    st.error("Logarithmic Y values must be positive.")
    st.stop()

# Calibration
st.header("Step 3: Calibrate your graph")

if st.button("Reset calibration"):
    st.session_state.calibration = []
    st.session_state.last_click = None
    st.session_state.selected_point = None
    st.session_state.revision += 1
    st.rerun()

points = st.session_state.calibration

instructions = [
    f"Click the axes intersection ({x_min:g}, {y_min:g}).",
    f"Click the X-axis reference ({x_max:g}, {y_min:g}).",
    f"Click the Y-axis reference ({x_min:g}, {y_max:g})."
]

st.progress(len(points) / 3)

if len(points) < 3:
    st.info(f"Calibration {len(points) + 1}/3: "
            + instructions[len(points)])
else:
    st.success("Three calibration points selected. Click a data point.")

# Draw calibration markers
display_image = image.copy()
draw = ImageDraw.Draw(display_image)

colors = ["blue", "red", "green"]

for i, (px, py) in enumerate(points):
    r = 5
    draw.ellipse(
        (px-r, py-r, px+r, py+r),
        fill=colors[i],
        outline="white",
        width=2
    )

if st.session_state.selected_point is not None:
    px, py = st.session_state.selected_point
    draw.ellipse(
        (px-5, py-5, px+5, py+5),
        fill="orange",
        outline="white",
        width=2
    )

# Interactive graph
click = streamlit_image_coordinates(
    display_image,
    key=f"plot_{st.session_state.revision}"
)

if click is not None and click != st.session_state.last_click:
    st.session_state.last_click = click

    point = (
        click["x"] * width / (click.get("width") or width),
        click["y"] * height / (click.get("height") or height)
    )

    if len(points) < 3:
        st.session_state.calibration.append(point)
    else:
        st.session_state.selected_point = point

    st.rerun()

# Convert image coordinates into graph coordinates
def convert_coordinates(pixel):
    origin, x_reference, y_reference = np.array(
        st.session_state.calibration,
        dtype=float
    )

    matrix = np.column_stack((
        x_reference - origin,
        y_reference - origin
    ))

    if np.linalg.cond(matrix) > 1000:
        raise ValueError("Invalid calibration points.")

    u, v = np.linalg.solve(
        matrix,
        np.array(pixel) - origin
    )

    if x_scale == "Logarithmic":
        x = 10 ** (
            np.log10(x_min)
            + u * (np.log10(x_max) - np.log10(x_min))
        )
    else:
        x = x_min + u * (x_max - x_min)

    if y_scale == "Logarithmic":
        y = 10 ** (
            np.log10(y_min)
            + v * (np.log10(y_max) - np.log10(y_min))
        )
    else:
        y = y_min + v * (y_max - y_min)

    return x, y

# Display calibrated coordinates
if len(points) == 3:
    try:
        convert_coordinates(points[0])

        st.header("Step 4: Digitize your graph")

        if st.session_state.selected_point is not None:
            x, y = convert_coordinates(
                st.session_state.selected_point
            )

            col1, col2 = st.columns(2)

            col1.metric(x_label, f"{x:.4f}")
            col2.metric(y_label, f"{y:.4f}")

        else:
            st.info("Click a data point to extract its X and Y values.")

    except (ValueError, np.linalg.LinAlgError):
        st.error(
            "Calibration is invalid. Reset and select "
            "three distinct, non-collinear reference points."
        )

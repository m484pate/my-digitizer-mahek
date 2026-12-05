
import streamlit as st
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(
    page_title="Plot Digitizer",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Plot Digitizer")

st.write(
    "Transform graph images into accurate, usable data."
)

st.header("Step 1: Upload your graph")

uploaded_file = st.file_uploader(
    "Choose an image of your graph",
    type=["png", "jpg", "jpeg", "gif", "tiff", "tif"]
)

if uploaded_file is not None:
    image = Image.open(uploaded_file).convert("RGB")

    st.success("Image uploaded successfully!")

    st.header("Step 2: Select a point")

    st.write("Click anywhere on your graph to test point selection.")

    coordinates = streamlit_image_coordinates(
        image,
        key="plot_image"
    )

    if coordinates is not None:
        st.write("Pixel X:", coordinates["x"])
        st.write("Pixel Y:", coordinates["y"])

else:
    st.info("Upload a graph image to get started.")
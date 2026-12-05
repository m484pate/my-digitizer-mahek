
import streamlit as st
import numpy as np
import pandas as pd
import hashlib
import csv
import io
import colorsys
import html
import uuid

from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from streamlit_image_coordinates import streamlit_image_coordinates


APP_NAME = "iGraph"

APP_ICON = ""

APP_TAGLINE = "Extract x-y data from graph images into accurate, usable data."

APP_DESCRIPTION = (
    "Easy to Use! Just upload a graph, calibrate its axes, capture data "
    "points and export your results as a CSV file."
)

ACCENT_COLOR = "#0F766E"

LOGO_FILE = "logo.webp"

DATASET_COLORS = [
    "#0072B2",
    "#D55E00",
    "#009E73",
    "#CC79A7",
    "#E69F00",
    "#56B4E9",
    "#8844AA"
]

CALIBRATION_COLORS = [
    "#2563EB",
    "#DC2626",
    "#16A34A"
]

MARKER_SIZE = 5

CALIBRATION_MARKER_SIZE = 7

UPLOAD_HEADING = "1. Upload graph"

AXIS_HEADING = "2. Configure x and y axes"

DIGITIZE_HEADING = "3. Calibrate and choose points"

REVIEW_HEADING = "4. Review extracted data"

EXPORT_HEADING = "5. Export data"

ADD_DATASET_TEXT = "＋ Add a dataset"

UNDO_TEXT = "↶ Undo last point"

DELETE_TEXT = "Delete dataset"

DOWNLOAD_TEXT = "⬇ Download CSV"

CSV_FILENAME = "digitized_graph_data.csv"

FOOTER_TEXT = "Developed by Mahek | NE111 | 2026"


st.set_page_config(
    page_title=APP_NAME,
    page_icon=APP_ICON,
    layout="wide"
)


accent_rgb = [
    int(ACCENT_COLOR[i:i + 2], 16) / 255
    for i in (1, 3, 5)
]

linear_rgb = [
    c / 12.92 if c <= 0.04045
    else ((c + 0.055) / 1.055) ** 2.4
    for c in accent_rgb
]

luminance = sum(
    c * weight
    for c, weight in zip(
        linear_rgb, [0.2126, 0.7152, 0.0722]
    )
)

button_text_color = (
    "#FFFFFF" if luminance < 0.179
    else "#000000"
)

st.markdown(
    f"""
    <style>

    h1 {{
        border-bottom: 4px solid {ACCENT_COLOR};
        padding-bottom: 12px;
    }}

    div[data-testid="stDownloadButton"] button {{
        background-color: {ACCENT_COLOR};
        border-color: {ACCENT_COLOR};
        color: {button_text_color};
    }}

    div[data-testid="stDownloadButton"] button:hover {{
        opacity: 0.85;
        color: {button_text_color};
    }}

    .block-container {{
        padding-top: 2.5rem;
        padding-bottom: 2rem;
    }}

    </style>
    """,
    unsafe_allow_html=True
)

if LOGO_FILE:

    logo_path = Path(__file__).parent / LOGO_FILE

    if logo_path.is_file():

        logo_column, title_column = st.columns([1, 7])

        with logo_column:
            st.image(str(logo_path), width=90)

        with title_column:
            st.title(APP_NAME)

    else:
        st.title(f"{APP_ICON} {APP_NAME}")

else:
    st.title(f"{APP_ICON} {APP_NAME}")

st.caption(APP_TAGLINE)

st.write(APP_DESCRIPTION)

st.divider()



def add_dataset(project):

    dataset_id = project["next_id"]

    project["next_id"] += 1

    if dataset_id <= len(DATASET_COLORS):

        color = DATASET_COLORS[dataset_id - 1]

    else:

        rgb = colorsys.hsv_to_rgb(
            (dataset_id * 0.61803398875) % 1,
            0.8,
            0.8
        )

        color = "#%02x%02x%02x" % tuple(
            round(c * 255) for c in rgb
        )

    project["datasets"].append({
        "id": dataset_id,
        "name": f"Dataset {dataset_id}",
        "color": color,
        "points": []
    })

    project["active"] = dataset_id

    project["selector_revision"] += 1


def active_dataset(project):

    for dataset in project["datasets"]:

        if dataset["id"] == project["active"]:
            return dataset

    return None



st.header(UPLOAD_HEADING)

uploaded_file = st.file_uploader(
    "Add an graph image",
    type=["png", "jpg", "jpeg", "gif", "tif", "tiff"],
    help="Supports colour and greyscale graph images."
)

if uploaded_file is None:

    st.session_state.pop("plot_project", None)

    st.info("Upload an image to begin digitizing.")

    with st.expander("How to use this application"):

        st.markdown("""
        1. Upload an image of your graph.
        2. Enter the axis labels and reference values.
        3. Select three calibration points.
        4. Create a dataset.
        5. Click the data points on the graph.
        6. Review and/or edit your extracted coordinates.
        7. Download your CSV file.
        """)

    st.stop()


# Open the uploaded image and convert it to RGB.

try:

    with Image.open(uploaded_file) as source:

        source.seek(0)

        image = ImageOps.exif_transpose(source)

        image = image.convert("RGBA")

        background = Image.new(
            "RGBA",
            image.size,
            "white"
        )

        background.alpha_composite(image)

        image = background.convert("RGB")

except Exception:

    st.error(
        "Unable to open this image. "
        "Please upload a valid image file."
    )

    st.stop()


# Identify the uploaded image.

image_id = hashlib.sha256(
    uploaded_file.getvalue()
).hexdigest()


# make sure to create a fresh project whenever a new image is uploaded.

if (
    "plot_project" not in st.session_state
    or st.session_state.plot_project["image_id"] != image_id
):

    st.session_state.plot_project = {
        "image_id": image_id,
        "token": uuid.uuid4().hex,
        "calibration": [],
        "datasets": [],
        "next_id": 1,
        "active": None,
        "last_click": None,
        "graph_revision": 0,
        "table_revision": 0,
        "selector_revision": 0
    }

    add_dataset(st.session_state.plot_project)


project = st.session_state.plot_project

token = project["token"]

zoom_key = f"zoom_{token}"
horizontal_key = f"horizontal_{token}"
vertical_key = f"vertical_{token}"


# Limit exceptionally large images for performance.

image.thumbnail(
    (1800, 1800),
    Image.Resampling.LANCZOS
)

image_width, image_height = image.size

st.success(
    f"Image uploaded successful: {uploaded_file.name}"
)

st.caption(
    f"Image dimensions: {image_width} × "
    f"{image_height} pixels"
)


# STEP 2: AXIS CONFIGURATION

st.header(AXIS_HEADING)

st.caption(
    "Enter the known numerical values of your three calibration points."
)

with st.expander(
    "Axis labels and Reference values",
    expanded=True
):

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("X-axis")

        x_label = st.text_input(
            "X-axis label",
            value="X",
            key=f"x_label_{token}"
        ).strip() or "X"

        x_scale = st.selectbox(
            "X-axis scale type",
            ["Linear", "Logarithmic"],
            key=f"x_scale_{token}"
        )

        x_log = x_scale == "Logarithmic"

        x_start = st.number_input(
            "X starting value",
            value=1.0 if x_log else 0.0,
            format="%.8g",
            key=f"x_start_{token}_{x_scale}"
        )

        x_end = st.number_input(
            "X reference value",
            value=10.0,
            format="%.8g",
            key=f"x_end_{token}_{x_scale}"
        )

    with col2:

        st.subheader("Y-axis")

        y_label = st.text_input(
            "Y-axis label",
            value="Y",
            key=f"y_label_{token}"
        ).strip() or "Y"

        y_scale = st.selectbox(
            "Y-axis scale type",
            ["Linear", "Logarithmic"],
            key=f"y_scale_{token}"
        )

        y_log = y_scale == "Logarithmic"

        y_start = st.number_input(
            "Y starting value",
            value=1.0 if y_log else 0.0,
            format="%.8g",
            key=f"y_start_{token}_{y_scale}"
        )

        y_end = st.number_input(
            "Y reference value",
            value=10.0,
            format="%.8g",
            key=f"y_end_{token}_{y_scale}"
        )


# Validate the reference values.

if not np.isfinite(
    [x_start, x_end, y_start, y_end]
).all():

    st.error("Please enter finite reference values.")

    st.stop()


if x_start == x_end or y_start == y_end:

    st.error(
        "Starting and reference values must be different!"
    )

    st.stop()


if (
    x_log and min(x_start, x_end) <= 0
) or (
    y_log and min(y_start, y_end) <= 0
):

    st.error(
        "Logarithmic axes require positive values!"
    )

    st.stop()



def calibration_matrix():

    origin, x_reference, y_reference = np.array(
        project["calibration"],
        dtype=float
    )

    matrix = np.column_stack((
        x_reference - origin,
        y_reference - origin
    ))

    if not np.isfinite(matrix).all():

        raise ValueError("Invalid calibration points.")

    if np.linalg.cond(matrix) > 1000:

        raise ValueError(
            "Calibration points must be distinct "
            "and cannot lie on the same line."
        )

    return origin, matrix


def scale_value(fraction, start, end, logarithmic):

    if logarithmic:

        with np.errstate(
            over="ignore",
            under="ignore"
        ):

            result = np.power(
                10.0,
                np.log10(start)
                + fraction * (
                    np.log10(end) - np.log10(start)
                )
            )

        if result <= 0:

            raise ValueError(
                "Logarithmic coordinate is outside "
                "the supported numerical range."
            )

    else:

        result = start + fraction * (end - start)

    if not np.isfinite(result):

        raise ValueError("Invalid numerical result.")

    return float(result)


def inverse_scale(value, start, end, logarithmic):

    if not np.isfinite(value):

        raise ValueError("Enter a valid numerical value.")

    if logarithmic:

        if value <= 0:

            raise ValueError(
                "Logarithmic coordinates must be positive."
            )

        return (
            np.log10(value) - np.log10(start)
        ) / (
            np.log10(end) - np.log10(start)
        )

    return (value - start) / (end - start)


# Convert image pixels into actual graph coordinates.

def pixel_to_graph(point):

    origin, matrix = calibration_matrix()

    u, v = np.linalg.solve(
        matrix,
        np.array(point, dtype=float) - origin
    )

    x = scale_value(
        u, x_start, x_end, x_log
    )

    y = scale_value(
        v, y_start, y_end, y_log
    )

    return x, y


# Reverse the calculation for the editable data table.

def graph_to_pixel(x, y):

    origin, matrix = calibration_matrix()

    u = inverse_scale(
        x, x_start, x_end, x_log
    )

    v = inverse_scale(
        y, y_start, y_end, y_log
    )

    pixel = origin + matrix @ np.array([u, v])

    if not np.isfinite(pixel).all():

        raise ValueError("Invalid point position.")

    return float(pixel[0]), float(pixel[1])




def refresh_graph():

    project["last_click"] = None

    project["graph_revision"] += 1


def reset_zoom():

    st.session_state[zoom_key] = 100

    st.session_state[horizontal_key] = 50

    st.session_state[vertical_key] = 50

    refresh_graph()


def clear_data():

    for dataset in project["datasets"]:

        dataset["points"] = []

    project["table_revision"] += 1


def reset_calibration():

    project["calibration"] = []

    clear_data()

    refresh_graph()


def undo_calibration():

    if project["calibration"]:

        project["calibration"].pop()

    clear_data()

    refresh_graph()


def undo_point():

    dataset = active_dataset(project)

    if dataset and dataset["points"]:

        dataset["points"].pop()

        project["table_revision"] += 1


def delete_dataset():

    project["datasets"] = [
        dataset
        for dataset in project["datasets"]
        if dataset["id"] != project["active"]
    ]

    if project["datasets"]:

        project["active"] = (
            project["datasets"][0]["id"]
        )

    else:

        add_dataset(project)

    project["selector_revision"] += 1

    project["table_revision"] += 1


# ==================================================
# STEP 3: CALIBRATION AND DIGITIZING
# ==================================================

st.divider()

st.header(DIGITIZE_HEADING)

valid_calibration = False

if len(project["calibration"]) == 3:

    try:

        calibration_matrix()

        valid_calibration = True

    except (ValueError, np.linalg.LinAlgError):

        valid_calibration = False


graph_column, control_column = st.columns([3, 2])


# ==================================================
# CALIBRATION AND DATASET CONTROLS
# ==================================================

with control_column:

    st.subheader("Calibration")

    st.progress(
        len(project["calibration"]) / 3
    )

    instructions = [
        f"Click the axes intersection "
        f"({x_start:g}, {y_start:g}).",

        f"Click the X-axis reference "
        f"({x_end:g}, {y_start:g}).",

        f"Click the Y-axis reference "
        f"({x_start:g}, {y_end:g})."
    ]

    calibration_count = len(
        project["calibration"]
    )

    if calibration_count < 3:

        st.info(
            f"Point {calibration_count + 1} of 3: "
            + instructions[calibration_count]
        )

    elif valid_calibration:

        st.success("Calibration complete!")

    else:

        st.error(
            "Invalid calibration. Undo or reset "
            "your calibration points."
        )


    # Display the calibration colour legend.

    calibration_names = [
        "Axes intersection",
        "X-axis reference",
        "Y-axis reference"
    ]

    for color, name in zip(
        CALIBRATION_COLORS,
        calibration_names
    ):

        st.markdown(
            f"""
            <span style="color:{color};">●</span>
            {name}
            """,
            unsafe_allow_html=True
        )


    st.button(
        "Undo calibration point",
        on_click=undo_calibration,
        disabled=not project["calibration"]
    )

    st.button(
        "Reset calibration and data",
        on_click=reset_calibration,
        disabled=not project["calibration"]
    )

    st.caption(
        "Resetting or undoing calibration clears "
        "captured points but keeps dataset names. "
        "Changing numerical reference values "
        "recalculates existing coordinates."
    )

    st.divider()

    st.subheader("Datasets")

    st.button(
        ADD_DATASET_TEXT,
        on_click=add_dataset,
        args=(project,),
        disabled=not valid_calibration
    )

    dataset_ids = [
        dataset["id"]
        for dataset in project["datasets"]
    ]

    active_index = dataset_ids.index(
        project["active"]
    )

    selected_id = st.selectbox(
        "Active dataset",
        options=dataset_ids,
        index=active_index,
        key=(
            f"dataset_selector_{token}_"
            f"{project['selector_revision']}"
        ),
        format_func=lambda ident: next(
            dataset["name"]
            for dataset in project["datasets"]
            if dataset["id"] == ident
        )
    )

    project["active"] = selected_id

    dataset = active_dataset(project)

    dataset["name"] = st.text_input(
        "Dataset name",
        value=dataset["name"],
        key=f"dataset_name_{token}_{dataset['id']}"
    ).strip() or f"Dataset {dataset['id']}"


    button1, button2 = st.columns(2)

    with button1:

        st.button(
            UNDO_TEXT,
            on_click=undo_point,
            disabled=not dataset["points"]
        )

    with button2:

        st.button(
            DELETE_TEXT,
            on_click=delete_dataset
        )


    st.caption(
        "New points are added to the active dataset."
    )

    st.markdown("**Dataset legend**")

    for dataset in project["datasets"]:

        safe_name = html.escape(dataset["name"])

        st.markdown(
            f"""
            <div style="
                display:flex;
                align-items:center;
                gap:10px;
                margin-bottom:8px;
            ">
                <span style="
                    background:{dataset['color']};
                    width:14px;
                    height:14px;
                    border-radius:50%;
                    display:inline-block;
                    flex-shrink:0;
                "></span>
                <span>
                    {safe_name} —
                    {len(dataset['points'])} points
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )


# ==================================================
# BONUS FEATURE 1: INTERACTIVE IMAGE ZOOM
# ==================================================

with graph_column:

    st.subheader("Interactive graph")

    zoom = st.slider(
        "Zoom level (%)",
        min_value=100,
        max_value=400,
        value=100,
        step=25,
        key=zoom_key,
        on_change=refresh_graph
    )

    if zoom > 100:

        st.caption(
            "Use the position sliders to move "
            "around the enlarged graph."
        )

    horizontal = st.slider(
        "Horizontal position",
        min_value=0,
        max_value=100,
        value=50,
        key=horizontal_key,
        on_change=refresh_graph,
        disabled=zoom == 100
    )

    vertical = st.slider(
        "Vertical position",
        min_value=0,
        max_value=100,
        value=50,
        key=vertical_key,
        on_change=refresh_graph,
        disabled=zoom == 100
    )

    st.button(
        "Reset zoom",
        on_click=reset_zoom
    )


    # Calculate the visible portion of the image.

    zoom_factor = zoom / 100

    crop_width = max(
        1,
        round(image_width / zoom_factor)
    )

    crop_height = max(
        1,
        round(image_height / zoom_factor)
    )

    left = round(
        (image_width - crop_width)
        * horizontal / 100
    )

    top = round(
        (image_height - crop_height)
        * vertical / 100
    )

    right = left + crop_width

    bottom = top + crop_height

    canvas = image.crop(
        (left, top, right, bottom)
    )


    # Resize the graph while maintaining its proportions.

    display_width = min(
        850,
        max(
            1,
            round(850 * crop_width / crop_height)
        )
    )

    display_height = max(
        1,
        round(
            crop_height
            * display_width / crop_width
        )
    )

    canvas = canvas.resize(
        (display_width, display_height),
        Image.Resampling.LANCZOS
    )

    draw = ImageDraw.Draw(canvas)


    # Convert stored image coordinates into positions
    # on the currently zoomed image.

    def display_position(point):

        px, py = point

        dx = (
            (px - left)
            * display_width / crop_width
        )

        dy = (
            (py - top)
            * display_height / crop_height
        )

        return dx, dy


    def draw_marker(point, color, radius):

        dx, dy = display_position(point)

        if (
            0 <= dx < display_width
            and 0 <= dy < display_height
        ):

            draw.ellipse(
                (
                    dx - radius,
                    dy - radius,
                    dx + radius,
                    dy + radius
                ),
                fill=color,
                outline="white",
                width=2
            )


    # Draw all three calibration points.

    for index, point in enumerate(
        project["calibration"]
    ):

        draw_marker(
            point,
            CALIBRATION_COLORS[index],
            CALIBRATION_MARKER_SIZE
        )


    # Draw every captured point from every dataset.

    for dataset in project["datasets"]:

        for point in dataset["points"]:

            draw_marker(
                point,
                dataset["color"],
                MARKER_SIZE
            )


    if valid_calibration:

        current_dataset = active_dataset(project)

        st.info(
            f"Click data points to add them to "
            f"{current_dataset['name']}."
        )


    # Capture mouse clicks on the graph.

    click = streamlit_image_coordinates(
        canvas,
        use_column_width=True,
        cursor="crosshair",
        key=(
            f"graph_{token}_"
            f"{project['graph_revision']}"
        )
    )


    # Only process new clicks.

    if (
        click is not None
        and click != project["last_click"]
    ):

        project["last_click"] = dict(click)

        clicked_width = (
            click.get("width") or display_width
        )

        clicked_height = (
            click.get("height") or display_height
        )


        # Convert zoomed clicks back to original pixels.

        px = (
            left
            + click["x"]
            * crop_width / clicked_width
        )

        py = (
            top
            + click["y"]
            * crop_height / clicked_height
        )

        point = (float(px), float(py))


        # During calibration, save the reference point.

        if len(project["calibration"]) < 3:

            project["calibration"].append(point)

            st.rerun()


        # After calibration, save it to the active dataset.

        elif valid_calibration:

            try:

                pixel_to_graph(point)

                active_dataset(project)["points"].append(
                    point
                )

                project["table_revision"] += 1

                st.rerun()

            except (
                ValueError,
                OverflowError,
                np.linalg.LinAlgError
            ):

                st.error(
                    "Unable to calculate this point."
                )


# Stop here until calibration is complete.

if not valid_calibration:

    st.divider()

    st.info(
        "Complete all three calibration points "
        "to begin extracting data."
    )

    st.stop()


# ==================================================
# STEP 4: DATA SUMMARY
# ==================================================

st.divider()

st.header(REVIEW_HEADING)

total_points = sum(
    len(dataset["points"])
    for dataset in project["datasets"]
)

metric1, metric2, metric3 = st.columns(3)

metric1.metric(
    "Datasets",
    len(project["datasets"])
)

metric2.metric(
    "Total data points",
    total_points
)

metric3.metric(
    "Calibration",
    "Complete"
)


# ==================================================
# BONUS FEATURE 2: LIVE EDITABLE DATA TABLE
# ==================================================

st.subheader("Live data editor")

st.caption(
    "Double-click a numerical cell to edit its "
    "coordinate. Press Enter to update the "
    "point on the graph automatically."
)

dataset = active_dataset(project)

st.write("Currently editing:", dataset["name"])


try:

    coordinates = [
        pixel_to_graph(point)
        for point in dataset["points"]
    ]

except (
    ValueError,
    OverflowError,
    np.linalg.LinAlgError
):

    st.error(
        "Some coordinates could not be calculated. "
        "Check your reference values."
    )

    st.stop()


if coordinates:

    original_table = pd.DataFrame(
        coordinates,
        columns=["x", "y"]
    )

    settings_id = hashlib.sha256(
        repr((
            x_start,
            x_end,
            y_start,
            y_end,
            x_scale,
            y_scale,
            x_label,
            y_label
        )).encode()
    ).hexdigest()[:12]


    editor_key = (
        f"editor_{token}_{dataset['id']}_"
        f"{project['table_revision']}_{settings_id}"
    )

    edited_table = st.data_editor(
        original_table,
        hide_index=True,
        num_rows="fixed",
        key=editor_key,
        column_config={
            "x": st.column_config.NumberColumn(
                x_label
            ),
            "y": st.column_config.NumberColumn(
                y_label
            )
        }
    )


    # Update graph markers when the table is edited.

    if not np.array_equal(
        edited_table.to_numpy(),
        original_table.to_numpy()
    ):

        try:

            new_points = []

            for i, row in edited_table.iterrows():

                x = float(row["x"])

                y = float(row["y"])


                # Preserve points that were not edited.

                if (
                    x == original_table.iloc[i]["x"]
                    and y == original_table.iloc[i]["y"]
                ):

                    new_points.append(
                        dataset["points"][i]
                    )

                    continue


                # Convert edited coordinates into pixels.

                px, py = graph_to_pixel(x, y)

                if not (
                    0 <= px < image_width
                    and 0 <= py < image_height
                ):

                    raise ValueError(
                        "The edited point is outside "
                        "the image."
                    )

                new_points.append((px, py))


            dataset["points"] = new_points

            project["table_revision"] += 1

            st.rerun()

        except (
            ValueError,
            TypeError,
            OverflowError,
            np.linalg.LinAlgError
        ) as error:

            st.warning(
                f"Edit not applied: {error}. "
                "Correct the value to continue."
            )

else:

    st.info(
        "Click points on the graph to populate "
        "the live data table."
    )


# ==================================================
# PREVIEW ALL DATASETS
# ==================================================

st.subheader("All datasets")

for dataset in project["datasets"]:

    safe_name = html.escape(dataset["name"])

    st.markdown(
        f"""
        <span style="color:{dataset['color']};">
            ●
        </span>
        <strong>{safe_name}</strong>
        """,
        unsafe_allow_html=True
    )

    try:

        rows = [
            pixel_to_graph(point)
            for point in dataset["points"]
        ]

    except (
        ValueError,
        OverflowError,
        np.linalg.LinAlgError
    ):

        st.error(
            "Check the axis reference values "
            "for this dataset."
        )

        st.stop()

    if rows:

        headers = [x_label, y_label]

        if x_label == y_label:

            headers = [
                f"{x_label} (X)",
                f"{y_label} (Y)"
            ]

        st.dataframe(
            pd.DataFrame(
                rows,
                columns=headers
            ),
            hide_index=True
        )

    else:

        st.caption("No points captured yet.")


# ==================================================
# STEP 5: CSV EXPORT
# ==================================================

st.divider()

st.header(EXPORT_HEADING)

st.caption(
    "Download all datasets in a single CSV file "
    "with their names and custom axis labels."
)


def create_csv():

    output = io.StringIO(newline="")

    writer = csv.writer(output)


    # Row 1: Dataset names.

    first_row = []

    for dataset in project["datasets"]:

        first_row.extend([
            dataset["name"],
            ""
        ])

    writer.writerow(first_row)


    # Row 2: Axis labels.

    second_row = []

    for dataset in project["datasets"]:

        second_row.extend([
            x_label,
            y_label
        ])

    writer.writerow(second_row)


    # Remaining rows: Actual X and Y coordinates.

    all_coordinates = []

    for dataset in project["datasets"]:

        rows = [
            pixel_to_graph(point)
            for point in dataset["points"]
        ]

        all_coordinates.append(rows)


    longest_dataset = max(
        (len(rows) for rows in all_coordinates),
        default=0
    )


    # Place datasets beside each other.
    # Empty cells fill any missing rows.

    for index in range(longest_dataset):

        csv_row = []

        for rows in all_coordinates:

            if index < len(rows):

                x, y = rows[index]

                csv_row.extend([
                    f"{x:.10g}",
                    f"{y:.10g}"
                ])

            else:

                csv_row.extend(["", ""])

        writer.writerow(csv_row)


    return output.getvalue().encode("utf-8-sig")


csv_file = create_csv()

st.download_button(
    label=DOWNLOAD_TEXT,
    data=csv_file,
    file_name=CSV_FILENAME,
    mime="text/csv",
    disabled=total_points == 0,
    type="primary"
)


# Allow users to inspect the CSV before downloading.

with st.expander("CSV format preview"):

    st.code(
        csv_file.decode("utf-8-sig"),
        language="text"
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(FOOTER_TEXT)

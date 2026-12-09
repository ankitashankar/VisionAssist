
import streamlit as st
import cv2
import pandas as pd
from datetime import datetime

from member1 import detect_objects
from announcement import announce_objects


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="VisionAssist",
    page_icon="👁️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# 2. SESSION STATE
# ==================================================

if "history" not in st.session_state:
    st.session_state.history = []

if "running" not in st.session_state:
    st.session_state.running = False

if "camera" not in st.session_state:
    st.session_state.camera = None

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Home"


# Handle navigation requests before creating the radio widget
if "page_request" in st.session_state:
    st.session_state.selected_page = (
        st.session_state.pop("page_request")
    )


# ==================================================
# 3. CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #F8F5EF;
    color: #26352D;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

h1, h2, h3 {
    color: #76551A !important;
}

p, label {
    color: #51483E;
}

[data-testid="stSidebar"] {
    background-color: #F5E3D5;
}

.stButton > button {
    background-color: #B58A25;
    color: white;
    border: none;
    border-radius: 10px;
    min-height: 52px;
    font-size: 17px;
    font-weight: 600;
    width: 100%;
    transition: 0.2s;
}

.stButton > button:hover {
    background-color: #76551A;
    color: white;
    border: none;
}

[data-testid="stMetric"] {
    background-color: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #E9E1D5;
}

.va-card {
    background-color: white;
    padding: 25px;
    border-radius: 14px;
    border: 1px solid #E9E1D5;
    margin-bottom: 15px;
    min-height: 150px;
}

.va-hero {
    background-color: #F5E3D5;
    padding: 45px 35px;
    border-radius: 18px;
    margin-bottom: 25px;
}

.va-hero h1 {
    font-size: 42px;
    line-height: 1.2;
    color: #76551A;
}

.va-hero h3 {
    color: #A78334;
    font-weight: 500;
}

.va-hero p {
    font-size: 18px;
    line-height: 1.7;
    color: #51483E;
}

hr {
    border-color: #E9E1D5;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. CAMERA CLEANUP
# ==================================================

def stop_camera():

    st.session_state.running = False

    if st.session_state.camera is not None:
        st.session_state.camera.release()
        st.session_state.camera = None


# ==================================================
# 5. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.markdown(
    """
    <h2 style="color:#76551A;">👁️ VisionAssist</h2>
    <p>Smart Object Recognition</p>
    """,
    unsafe_allow_html=True
)

st.sidebar.divider()

pages = [
    "Home",
    "Live Detection",
    "Detection History",
    "About"
]

page = st.sidebar.radio(
    "NAVIGATION",
    pages,
    key="selected_page"
)

st.sidebar.divider()

st.sidebar.markdown("""
### Accessibility Features

- 🔍 Real-time object detection
- 🔊 Audio announcements
- 📍 Position identification
- 📋 Detection history
""")

st.sidebar.caption(
    "Computer Vision & Assistive Technology"
)


# Release camera when leaving Live Detection
if page != "Live Detection" and st.session_state.running:
    stop_camera()


# ==================================================
# 6. HOME PAGE
# ==================================================

if page == "Home":

    st.markdown(
        """
        <div class="va-hero">

            <h1>SEE YOUR WORLD DIFFERENTLY.</h1>

            <h3>
                Smart Object Detection & Voice Assistance
            </h3>

            <p>
                Understand your surroundings through
                real-time object recognition and audio
                announcements.
            </p>

            <p>
                Designed to support visually impaired
                people with better environmental awareness.
            </p>

        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button("▶ START USING VISIONASSIST"):

        st.session_state.page_request = "Live Detection"
        st.rerun()

    st.divider()

    st.subheader("Explore VisionAssist")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown(
            """
            <div class="va-card">
                <h2>🔍 Object Detection</h2>
                <p>
                    Identify everyday objects such as people,
                    bottles, chairs, bags and more using
                    artificial intelligence.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            """
            <div class="va-card">
                <h2>📍 Position Detection</h2>
                <p>
                    Understand whether an object is located
                    on the left, centre or right side
                    of the camera view.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:

        st.markdown(
            """
            <div class="va-card">
                <h2>🔊 Voice Assistance</h2>
                <p>
                    Hear spoken announcements describing
                    detected objects and their approximate
                    positions.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown(
            """
            <div class="va-card">
                <h2>📋 Detection History</h2>
                <p>
                    Review previously detected objects,
                    their positions and detection times.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()

    st.markdown(
        """
        <div class="va-hero">

            <h2>Designed for Accessibility</h2>

            <p>
                Simple controls, clear information,
                high-visibility buttons and audio-first
                interaction make VisionAssist easier to use.
            </p>

        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# 7. LIVE CAMERA PANEL
# ==================================================

@st.fragment(run_every=0.2)
def camera_panel():

    st.subheader("📊 Detection Dashboard")

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Total Detections",
        len(st.session_state.history)
    )

    metric2.metric(
        "Unique Objects",
        len(set(
            item["Object"]
            for item in st.session_state.history
        ))
    )

    metric3.metric(
        "System Status",
        "Running" if st.session_state.running else "Stopped"
    )

    st.divider()

    left, right = st.columns([1.5, 1])

    with left:
        st.subheader("📷 Live Camera")
        camera_placeholder = st.empty()

    with right:
        st.subheader("🔍 Detection Results")
        result_placeholder = st.empty()

        st.subheader("🔊 Voice Assistance")
        voice_placeholder = st.empty()

    # CAMERA STOPPED
    if not st.session_state.running:

        if st.session_state.camera is not None:
            st.session_state.camera.release()
            st.session_state.camera = None

        camera_placeholder.info(
            "Camera is stopped. Press Start Detection to begin."
        )

        result_placeholder.info(
            "No active detections."
        )

        voice_placeholder.warning(
            "Voice assistance is inactive."
        )

        return

    # OPEN CAMERA ONLY WHEN REQUIRED
    if st.session_state.camera is None:

        st.session_state.camera = cv2.VideoCapture(0)

    cap = st.session_state.camera

    if not cap.isOpened():

        st.error(
            "Camera not found. Please check your webcam."
        )

        stop_camera()
        return

    # READ ONE FRAME
    ret, frame = cap.read()

    if not ret:

        st.error("Unable to read camera.")

        stop_camera()
        return

    # YOLO DETECTION
    detections, output_frame = detect_objects(frame)

    # VOICE ANNOUNCEMENTS
    announce_objects(detections)

    # DISPLAY CAMERA
    output_frame = cv2.cvtColor(
        output_frame,
        cv2.COLOR_BGR2RGB
    )

    camera_placeholder.image(
        output_frame,
        channels="RGB",
        use_container_width=True
    )

    # DISPLAY DETECTION RESULTS
    if detections:

        rows = []

        for obj in detections:

            rows.append({
                "Object": obj["name"],
                "Position": obj["position"],
                "Confidence": f'{obj["confidence"]:.0%}'
            })

            entry = {
                "Time": datetime.now().strftime("%H:%M:%S"),
                "Object": obj["name"],
                "Position": obj["position"],
                "Confidence": f'{obj["confidence"]:.0%}'
            }

            if entry not in st.session_state.history:
                st.session_state.history.append(entry)

        # Limit history to 500 records
        st.session_state.history = (
            st.session_state.history[-500:]
        )

        result_placeholder.dataframe(
            pd.DataFrame(rows),
            use_container_width=True,
            hide_index=True
        )

        voice_placeholder.success(
            "Voice announcements are enabled."
        )

    else:

        result_placeholder.info(
            "No objects detected."
        )

        voice_placeholder.info(
            "Waiting for objects..."
        )


# ==================================================
# 8. LIVE DETECTION PAGE
# ==================================================

if page == "Live Detection":

    st.title("Live Object Detection")

    st.write(
        "Identify objects around you and hear their positions."
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button("▶ START DETECTION"):

            if st.session_state.camera is not None:
                st.session_state.camera.release()
                st.session_state.camera = None

            st.session_state.running = True

    with col2:

        if st.button("⏹ STOP DETECTION"):

            stop_camera()

    st.divider()

    camera_panel()


# ==================================================
# 9. DETECTION HISTORY PAGE
# ==================================================

if page == "Detection History":

    st.title("📋 Detection History")

    st.write(
        "Review the objects identified by VisionAssist."
    )

    if st.session_state.history:

        st.metric(
            "Total Recorded Entries",
            len(st.session_state.history)
        )

        st.dataframe(
            pd.DataFrame(st.session_state.history),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No detection history available yet."
        )

    st.divider()

    if st.button("🗑️ CLEAR HISTORY"):

        st.session_state.history = []
        st.rerun()


# ==================================================
# 10. ABOUT PAGE
# ==================================================

if page == "About":

    st.title("About VisionAssist")

    st.markdown(
        """
        <div class="va-hero">

            <h1>VisionAssist</h1>

            <h3>
                Real-Time Object Recognition and
                Audio Assistance System
            </h3>

            <p>
                VisionAssist is a computer vision-based
                assistive application designed to help
                visually impaired people understand
                their immediate surroundings.
            </p>

        </div>
        """,
        unsafe_allow_html=True
    )

    st.subheader("Technology Stack")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("""
        - Python
        - OpenCV
        - YOLO11n
        - Ultralytics
        """)

    with col2:

        st.markdown("""
        - Streamlit
        - pyttsx3 / Windows SAPI
        - NumPy
        - Threading and Queue
        """)

    st.subheader("How It Works")

    st.markdown("""
    1. Camera captures the surroundings.
    2. YOLO identifies objects in the video.
    3. The system calculates object positions.
    4. Text-to-Speech announces detected objects.
    5. Detection information is recorded in history.
    """)


# ==================================================
# 11. FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <p style="
        text-align:center;
        color:#8A806F;
        font-size:14px;
    ">
        VisionAssist | Computer Vision and Assistive Technology Project
    </p>
    """,
    unsafe_allow_html=True
)

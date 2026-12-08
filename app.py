
import gradio as gr
import cv2

from member1 import detect_objects
from announcement import announce_objects


def process_frame(frame):
    if frame is None:
        return None

    # Convert webcam image to OpenCV format
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    # Detect objects
    detections, output_frame = detect_objects(frame)

    # Announce detected objects
    announce_objects(detections)

    # Convert back for website display
    output_frame = cv2.cvtColor(
        output_frame, cv2.COLOR_BGR2RGB
    )

    return output_frame


with gr.Blocks(title="VisionAssist") as demo:

    gr.Markdown("""
    # VisionAssist
    ### AI-Powered Assistive Object Recognition System

    Detect everyday objects and hear their approximate positions.
    """)

    gr.Markdown("### Live Camera Detection")

    with gr.Row():
        camera = gr.Image(
            sources=["webcam"],
            streaming=True,
            type="numpy",
            label="Webcam"
        )

        output = gr.Image(
            label="Object Detection Result"
        )

    camera.stream(
        fn=process_frame,
        inputs=camera,
        outputs=output
    )

    gr.Markdown("""
    ### Features
    - Real-time object detection
    - Left, centre and right position identification
    - Voice announcements
    - Repeated announcement prevention
    """)


demo.launch()

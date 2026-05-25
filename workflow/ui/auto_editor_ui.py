"""Gradio UI for the ViralFlow Auto-Editor."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import gradio as gr

try:
    from workflow.modules.auto_editor import AutoEditor
except ImportError:
    # Allow running module directly during development
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from modules.auto_editor import AutoEditor

logger = logging.getLogger("viralflow.auto_editor_ui")

DEFAULT_OUTPUT_DIR = Path("output")


def create_ui() -> gr.Blocks:
    """Build and return the Gradio Blocks interface."""
    editor = AutoEditor(output_dir=DEFAULT_OUTPUT_DIR)

    with gr.Blocks(title="ViralFlow Auto-Editor") as demo:
        gr.Markdown("# ViralFlow Auto-Editor")
        gr.Markdown(
            "Drop your raw footage and trending sound, pick a template, and let AI "
            "edit your viral clip."
        )

        with gr.Row():
            with gr.Column(scale=1):
                video_input = gr.Video(
                    label="Raw Footage",
                    sources=["upload"],
                )
                sound_input = gr.Audio(
                    label="Trending Sound / BGM",
                    sources=["upload"],
                    type="filepath",
                )
                template_dropdown = gr.Dropdown(
                    choices=["fit-check", "lip-sync"],
                    value="fit-check",
                    label="Template",
                )
                edit_btn = gr.Button("Edit", variant="primary")

            with gr.Column(scale=1):
                output_video = gr.Video(
                    label="Rendered Preview",
                    interactive=False,
                )
                download_file = gr.File(
                    label="Download",
                    visible=False,
                )
                status_text = gr.Textbox(
                    label="Status",
                    interactive=False,
                    value="Ready",
                )

        def on_edit(video: str | None, sound: str | None, template: str) -> tuple:
            if not video or not sound:
                return (
                    None,
                    {"visible": False},
                    "Please upload both video and sound.",
                )

            try:
                result_path = editor.edit(Path(video), Path(sound), template)
                return (
                    str(result_path),
                    {"value": str(result_path), "visible": True},
                    f"Done! Saved to {result_path}",
                )
            except Exception as exc:
                logger.exception("Editing failed")
                return (
                    None,
                    {"visible": False},
                    f"Error: {exc}",
                )

        edit_btn.click(
            fn=on_edit,
            inputs=[video_input, sound_input, template_dropdown],
            outputs=[output_video, download_file, status_text],
        )

    return demo


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    ui = create_ui()
    ui.launch(server_name="0.0.0.0", server_port=7860)

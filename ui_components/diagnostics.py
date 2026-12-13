"""Technical Mode ML Runtime Diagnostics panel."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st

NOT_RECORDED = "Not Recorded"


def _fmt_value(value: Any, fallback: str = NOT_RECORDED) -> str:
    if value is None or value == "":
        return fallback
    return str(value)


def render_diagnostics_panel(
    diagnostics: dict[str, Any],
    last_metrics: dict[str, Any] | None = None,
) -> None:
    """Render verified ML runtime and artifact metadata in Technical Mode."""
    artifacts_ready = bool(diagnostics.get("artifacts_ready"))
    model_loaded = bool(diagnostics.get("model_loaded"))

    if artifacts_ready and model_loaded:
        status_cls = "ew-status-pill ew-status-pill--ok"
        status_text = "Artifacts Ready · Model Loaded"
    elif artifacts_ready:
        status_cls = "ew-status-pill ew-status-pill--warn"
        status_text = "Artifacts Ready · Model Lazy (Not Yet Loaded)"
    else:
        status_cls = "ew-status-pill ew-status-pill--err"
        status_text = "Artifacts Unavailable"

    video_count = diagnostics.get("video_count")
    video_count_str = f"{int(video_count):,}" if isinstance(video_count, int) else "Unavailable"

    dims = diagnostics.get("dimensions")
    dims_str = f"{int(dims)}d ({diagnostics.get('embeddings_dtype') or 'float32'})" if isinstance(dims, int) else "Unavailable"

    if last_metrics:
        cold_label = "Cold start" if last_metrics.get("cold_start") else "Warm inference"
        total_ms = last_metrics.get("total_ms", 0.0)
        inf_ms = last_metrics.get("inference_ms", 0.0)
        load_ms = last_metrics.get("model_load_ms", 0.0)
        if last_metrics.get("cold_start"):
            latency_str = f"{total_ms:.1f} ms total ({load_ms:.1f} ms load + {inf_ms:.1f} ms infer · {cold_label})"
        else:
            latency_str = f"{inf_ms:.1f} ms ({cold_label})"
    else:
        latency_str = "No query measured yet"

    items = [
        ("Model Identity", _fmt_value(diagnostics.get("model"), "Unavailable")),
        ("Catalog Version", _fmt_value(diagnostics.get("catalog_version"), "Unavailable")),
        ("Indexed Video Count", video_count_str),
        ("Embedding Dimensions", dims_str),
        ("Retrieval Algorithm", _fmt_value(diagnostics.get("retrieval_algorithm"), "Unavailable")),
        ("Index Format", _fmt_value(diagnostics.get("index_format"), "Unavailable")),
        ("Runtime Inference Device", _fmt_value(diagnostics.get("runtime_device"), "cpu")),
        ("Measured Query Latency", latency_str),
        ("Build Timestamp", _fmt_value(diagnostics.get("build_timestamp"), NOT_RECORDED)),
        ("Index-Generation Device", _fmt_value(diagnostics.get("index_generation_device"), NOT_RECORDED)),
        ("HTTP Service Liveness", "GET /health (no model init)"),
        ("Readiness & API Routes", "GET /ready · POST /recommend"),
    ]

    cards_html = []
    for label, value in items:
        cards_html.append(
            '<div class="ew-diag-item">'
            f'  <div class="ew-diag-key">{html.escape(label)}</div>'
            f'  <div class="ew-diag-val">{html.escape(value)}</div>'
            '</div>'
        )

    error_banner = ""
    if diagnostics.get("error"):
        error_banner = (
            f'<p style="color:#B42318;font-size:0.84rem;margin:0 0 0.75rem 0;">'
            f'Artifact check error: {html.escape(str(diagnostics["error"]))}</p>'
        )

    st.markdown(
        f"""
        <div class="ew-diag-card">
            <div class="ew-diag-header">
                <h3 class="ew-diag-title">ML Runtime Diagnostics</h3>
                <span class="{status_cls}">{html.escape(status_text)}</span>
            </div>
            {error_banner}
            <div class="ew-diag-grid">
                {''.join(cards_html)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

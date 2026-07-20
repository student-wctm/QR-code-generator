import streamlit as st
import qrcode
import qrcode.image.svg
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import (
    RoundedModuleDrawer,
    CircleModuleDrawer,
    SquareModuleDrawer,
    GappedSquareModuleDrawer,
)
from qrcode.image.styles.colormasks import (
    SolidFillColorMask,
    HorizontalGradiantColorMask,
    VerticalGradiantColorMask,
    RadialGradiantColorMask,
)
from PIL import Image, ImageDraw
import io
import base64

# ── helpers ───────────────────────────────────────────────────────────────────
def hex_to_rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))

def build_content(tab: str, fields: dict) -> str:
    if tab == "URL":
        return fields.get("url", "").strip()
    if tab == "TEXT":
        return fields.get("text", "").strip()
    if tab == "EMAIL":
        addr  = fields.get("email", "")
        subj  = fields.get("subject", "")
        body  = fields.get("body", "")
        return f"mailto:{addr}?subject={subj}&body={body}"
    if tab == "PHONE":
        return f"tel:{fields.get('phone', '').strip()}"
    if tab == "SMS":
        return f"sms:{fields.get('sms_to', '').strip()}?body={fields.get('sms_body', '').strip()}"
    if tab == "YOUTUBE":
        return fields.get("yt_url", "").strip()
    if tab == "WIFI":
        ssid = fields.get("ssid", "")
        pw   = fields.get("wifi_pw", "")
        sec  = fields.get("wifi_sec", "WPA")
        return f"WIFI:T:{sec};S:{ssid};P:{pw};;"
    return ""


def generate_qr_image(
    content: str,
    fg_color: str,
    bg_color: str,
    gradient_style: str,
    grad_color2: str,
    body_shape: str,
    box_size: int = 12,
    border: int = 4,
) -> Image.Image:
    """Generate a styled QR PIL image."""
    ec = qrcode.constants.ERROR_CORRECT_H

    # Module drawer
    drawer_map = {
        "Squares":  SquareModuleDrawer(),
        "Dots":     CircleModuleDrawer(),
        "Rounded":  RoundedModuleDrawer(),
        "Gapped":   GappedSquareModuleDrawer(),
    }
    drawer = drawer_map.get(body_shape, SquareModuleDrawer())

    fg_rgb = hex_to_rgb(fg_color)
    bg_rgb = hex_to_rgb(bg_color)
    g2_rgb = hex_to_rgb(grad_color2)

    # Color mask
    if gradient_style == "Horizontal":
        mask = HorizontalGradiantColorMask(
            back_color=bg_rgb, left_color=fg_rgb, right_color=g2_rgb
        )
    elif gradient_style == "Vertical":
        mask = VerticalGradiantColorMask(
            back_color=bg_rgb, top_color=fg_rgb, bottom_color=g2_rgb
        )
    elif gradient_style == "Radial":
        mask = RadialGradiantColorMask(
            back_color=bg_rgb, center_color=fg_rgb, edge_color=g2_rgb
        )
    else:  # Solid
        mask = SolidFillColorMask(front_color=fg_rgb, back_color=bg_rgb)

    qr = qrcode.QRCode(
        version=None,
        error_correction=ec,
        box_size=box_size,
        border=border,
    )
    qr.add_data(content)
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=drawer,
        color_mask=mask,
    ).convert("RGBA")
    return img


def apply_logo(qr_img: Image.Image, logo_bytes: bytes) -> Image.Image:
    """Paste a logo centered on the QR code."""
    logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
    qr_w, qr_h = qr_img.size
    logo_max = int(min(qr_w, qr_h) * 0.22)
    logo.thumbnail((logo_max, logo_max), Image.Resampling.LANCZOS)
    lw, lh = logo.size
    pos = ((qr_w - lw) // 2, (qr_h - lh) // 2)
    # White rounded background behind logo
    pad = 8
    bg = Image.new("RGBA", (lw + pad * 2, lh + pad * 2), (255, 255, 255, 255))
    mask_bg = Image.new("L", bg.size, 0)
    ImageDraw.Draw(mask_bg).rounded_rectangle(
        [(0, 0), (bg.width - 1, bg.height - 1)], radius=10, fill=255
    )
    bg.putalpha(mask_bg)
    qr_img.paste(bg, (pos[0] - pad, pos[1] - pad), bg)
    qr_img.paste(logo, pos, logo)
    return qr_img


def resize_for_download(img: Image.Image, dl_w: int, dl_h: int) -> Image.Image:
    """Scale QR square to fill short side, center on white canvas."""
    side = min(dl_w, dl_h)
    qr_sq = img.convert("RGB").resize((side, side), Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (dl_w, dl_h), "white")
    canvas.paste(qr_sq, ((dl_w - side) // 2, (dl_h - side) // 2))
    return canvas


def generate_svg(content: str) -> bytes:
    factory = qrcode.image.svg.SvgPathImage
    qr = qrcode.QRCode(image_factory=factory, error_correction=qrcode.constants.ERROR_CORRECT_H)
    qr.add_data(content)
    qr.make(fit=True)
    img = qr.make_image()
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue()


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="QR Code Generator Pro",
    page_icon="🔳",
    layout="wide",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Hide default streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 0 !important; padding-bottom: 2rem; max-width: 100% !important; }

/* ── Header band ── */
.header-band {
    background: linear-gradient(135deg, #1a237e 0%, #283593 50%, #1565c0 100%);
    padding: 1.4rem 2.5rem;
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 1.5rem;
    box-shadow: 0 4px 20px rgba(21,101,192,0.35);
}
.header-logo { font-size: 1.7rem; font-weight: 800; color: #fff; letter-spacing: -0.5px; }
.header-logo span { color: #64b5f6; }
.header-badge {
    background: rgba(255,255,255,0.15); color: #e3f2fd;
    padding: 0.25rem 0.9rem; border-radius: 20px; font-size: 0.78rem; font-weight: 600;
    border: 1px solid rgba(255,255,255,0.25);
}

/* ── Main cards ── */
.card {
    background: #fff; border-radius: 16px;
    padding: 1.4rem 1.6rem;
    box-shadow: 0 2px 16px rgba(0,0,0,0.08);
    margin-bottom: 1rem;
}
.card-title {
    font-size: 0.7rem; font-weight: 700; letter-spacing: 1.5px;
    color: #1565c0; text-transform: uppercase; margin-bottom: 0.8rem;
}

/* ── Content-type tabs ── */
div[data-testid="stTabs"] button {
    font-size: 0.72rem !important; font-weight: 600 !important;
    letter-spacing: 0.8px !important; padding: 0.35rem 0.7rem !important;
    border-radius: 8px !important; text-transform: uppercase;
}
div[data-testid="stTabs"] button[aria-selected="true"] {
    background: #1565c0 !important; color: #fff !important;
}

/* ── Expanders ── */
div[data-testid="stExpander"] summary {
    font-size: 0.82rem; font-weight: 600; color: #283593;
    background: #f0f4ff; border-radius: 10px; padding: 0.5rem 0.8rem;
}
div[data-testid="stExpander"] { border: none !important; border-radius: 10px !important; }

/* ── Quality slider ── */
.quality-label {
    text-align: center; font-size: 0.92rem; font-weight: 700;
    color: #1565c0; margin-top: -0.4rem; margin-bottom: 0.5rem;
}

/* ── Primary button ── */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #1565c0, #1a237e) !important;
    color: #fff !important; border: none !important; border-radius: 10px !important;
    font-weight: 700 !important; font-size: 0.88rem !important;
    padding: 0.55rem 1.2rem !important; width: 100% !important;
    transition: opacity 0.2s !important;
}
div[data-testid="stButton"] > button:hover { opacity: 0.87 !important; }

/* ── Download button ── */
div[data-testid="stDownloadButton"] > button {
    background: linear-gradient(135deg, #00897b, #00695c) !important;
    color: #fff !important; border: none !important; border-radius: 10px !important;
    font-weight: 700 !important; font-size: 0.88rem !important;
    padding: 0.55rem 1.2rem !important; width: 100% !important;
}
div[data-testid="stDownloadButton"] > button:hover { opacity: 0.87 !important; }

/* ── Alt-format buttons ── */
.alt-btn {
    display: inline-block; padding: 0.3rem 1rem;
    border: 1.5px solid #b0bec5; border-radius: 8px;
    font-size: 0.78rem; font-weight: 600; color: #546e7a;
    cursor: pointer; text-align: center; background: #fafafa;
    transition: border-color 0.2s, color 0.2s;
}
.alt-btn:hover { border-color: #1565c0; color: #1565c0; }

/* ── Preview area ── */
.preview-box {
    background: #f8f9ff; border: 2px dashed #c5cae9;
    border-radius: 16px; padding: 1.5rem;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    min-height: 260px;
}
.preview-hint { color: #9e9e9e; font-size: 0.85rem; text-align: center; margin-top: 0.5rem; }
</style>
""", unsafe_allow_html=True)


# ── Header band ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="header-band">
  <div class="header-logo">🔳 QR Code <span>Generator Pro</span></div>
  <div class="header-badge">✦ Premium · Free to Use</div>
</div>
""", unsafe_allow_html=True)

# ── Quality map (slider index → label + dimensions) ──────────────────────────
QUALITY_OPTIONS = [
    ("Low  —  480p",     854,  480),
    ("Medium  —  720p",  1280, 720),
    ("High  —  1080p",   1920, 1080),
    ("Ultra  —  4K",     3840, 2160),
]

# ── Session state defaults ────────────────────────────────────────────────────
if "qr_image" not in st.session_state:
    st.session_state.qr_image = None
if "qr_content" not in st.session_state:
    st.session_state.qr_content = ""

# ═══════════════════════════ TWO-COLUMN LAYOUT ════════════════════════════════
left_col, right_col = st.columns([1.05, 0.95], gap="large")

# ╔══════════════════════════ LEFT COLUMN ══════════════════════════════════════
with left_col:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">Select Content Type</div>', unsafe_allow_html=True)

    TABS = ["URL", "TEXT", "EMAIL", "PHONE", "SMS", "YOUTUBE", "WIFI"]
    tabs = st.tabs(TABS)
    fields: dict = {}
    active_tab = None

    # Track which tab is active via session state flag
    for i, (tab_name, tab_obj) in enumerate(zip(TABS, tabs)):
        with tab_obj:
            if tab_name == "URL":
                fields["url"] = st.text_input(
                    "Your URL", value="https://www.example.com",
                    placeholder="https://yourwebsite.com", key="url_input", label_visibility="collapsed"
                )
                st.caption("Paste any website, Google Drive, YouTube or app link.")
                active_tab = "URL"

            elif tab_name == "TEXT":
                fields["text"] = st.text_area(
                    "Text", placeholder="Type any plain text here…",
                    key="text_input", height=100, label_visibility="collapsed"
                )
                active_tab = "TEXT"

            elif tab_name == "EMAIL":
                fields["email"]   = st.text_input("Email Address", placeholder="you@example.com", key="em_addr")
                fields["subject"] = st.text_input("Subject", placeholder="Hello!", key="em_subj")
                fields["body"]    = st.text_area("Body", placeholder="Message…", key="em_body", height=80)
                active_tab = "EMAIL"

            elif tab_name == "PHONE":
                fields["phone"] = st.text_input("Phone Number", placeholder="+1 555 000 0000", key="phone_in")
                active_tab = "PHONE"

            elif tab_name == "SMS":
                fields["sms_to"]   = st.text_input("To (Phone Number)", placeholder="+1 555 000 0000", key="sms_to")
                fields["sms_body"] = st.text_area("Message", placeholder="Your SMS text…", key="sms_body", height=80)
                active_tab = "SMS"

            elif tab_name == "YOUTUBE":
                fields["yt_url"] = st.text_input(
                    "YouTube URL", value="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    key="yt_in", label_visibility="collapsed"
                )
                st.caption("Paste the full YouTube video or channel URL.")
                active_tab = "YOUTUBE"

            elif tab_name == "WIFI":
                fields["ssid"]     = st.text_input("Network Name (SSID)", placeholder="MyWiFiNetwork", key="ssid")
                fields["wifi_pw"]  = st.text_input("Password", placeholder="password123", type="password", key="wpw")
                fields["wifi_sec"] = st.selectbox("Security", ["WPA", "WEP", "nopass"], key="wsec")
                active_tab = "WIFI"

    st.markdown('</div>', unsafe_allow_html=True)


    # ── Colors expander ───────────────────────────────────────────────────────
    with st.expander("🎨  Set Colors", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            fg_color = st.color_picker("Foreground (QR Body)", value="#1a237e", key="fg")
        with c2:
            bg_color = st.color_picker("Background", value="#ffffff", key="bg")

        gradient_style = st.selectbox(
            "Color Style",
            ["Solid", "Horizontal", "Vertical", "Radial"],
            key="grad_style",
            help="Solid uses Foreground only. Gradient blends Foreground → Accent color."
        )
        grad_color2 = st.color_picker("Accent / Gradient End Color", value="#1565c0", key="fg2")

    # ── Logo expander ─────────────────────────────────────────────────────────
    with st.expander("🖼️  Add Logo Image", expanded=False):
        logo_file = st.file_uploader(
            "Upload logo (PNG or JPG — transparent PNG recommended)",
            type=["png", "jpg", "jpeg"],
            key="logo_upload",
        )
        if logo_file:
            st.image(logo_file, width=80, caption="Logo preview")

    # ── Design expander ───────────────────────────────────────────────────────
    with st.expander("✏️  Customize Design", expanded=False):
        body_shape = st.radio(
            "Body Shape",
            ["Squares", "Dots", "Rounded", "Gapped"],
            horizontal=True,
            key="body_shape",
        )
        st.caption(
            "**Eye Shape** — The 3 corner squares always use standard square eyes "
            "for maximum scanner compatibility."
        )
        box_size = st.slider("Preview Box Size", 6, 18, 10, key="box_size",
                             help="Controls on-screen preview detail; download resolution is set on the right.")


# ╔══════════════════════════ RIGHT COLUMN ═════════════════════════════════════
with right_col:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">Live Preview</div>', unsafe_allow_html=True)

    # Determine current content from whichever tab was last interacted with.
    # We resolve by trying each tab key in order — first non-empty wins.
    def resolve_content(fields: dict) -> str:
        """Pick the best non-empty content from available fields."""
        for key in ["url", "yt_url", "text", "email", "phone", "sms_to", "ssid"]:
            val = fields.get(key, "").strip()
            if val:
                # Re-build proper content string based on which field it is
                if key in ("url", "yt_url"):
                    return val
                if key == "text":
                    return val
                if key == "email":
                    return build_content("EMAIL", fields)
                if key == "phone":
                    return build_content("PHONE", fields)
                if key == "sms_to":
                    return build_content("SMS", fields)
                if key == "ssid":
                    return build_content("WIFI", fields)
        return ""

    content = resolve_content(fields)

    # ── Quality slider ────────────────────────────────────────────────────────
    quality_idx = st.slider(
        "Resolution / Download Quality",
        min_value=0, max_value=3, value=1, step=1,
        format="%d",
        key="quality_slider",
    )
    ql, dl_w, dl_h = QUALITY_OPTIONS[quality_idx]
    labels = ["480p (854×480)", "720p (1280×720)", "1080p (1920×1080)", "4K (3840×2160)"]
    st.markdown(
        f'<div class="quality-label">📐 {labels[quality_idx]}</div>',
        unsafe_allow_html=True,
    )

    # ── Create button ─────────────────────────────────────────────────────────
    btn_c1, btn_c2 = st.columns(2)
    with btn_c1:
        create_clicked = st.button("✦  Create QR Code", key="create_btn")
    with btn_c2:
        placeholder_dl = st.empty()  # download button rendered after generation

    # ── Auto-generate or on button click ──────────────────────────────────────
    should_generate = create_clicked or (
        content and st.session_state.get("qr_content") != content
    )

    if should_generate and content:
        with st.spinner("Generating…"):
            try:
                qr_img = generate_qr_image(
                    content=content,
                    fg_color=st.session_state.get("fg", "#1a237e"),
                    bg_color=st.session_state.get("bg", "#ffffff"),
                    gradient_style=st.session_state.get("grad_style", "Solid"),
                    grad_color2=st.session_state.get("fg2", "#1565c0"),
                    body_shape=st.session_state.get("body_shape", "Squares"),
                    box_size=st.session_state.get("box_size", 10),
                )
                if logo_file:
                    logo_file.seek(0)
                    qr_img = apply_logo(qr_img, logo_file.read())
                st.session_state.qr_image   = qr_img
                st.session_state.qr_content = content
            except Exception as e:
                st.error(f"Generation error: {e}")


    # ── Preview display ───────────────────────────────────────────────────────
    if st.session_state.qr_image is not None:
        qr_display = st.session_state.qr_image
        preview_side = min(420, 420)
        disp = qr_display.convert("RGB").resize(
            (preview_side, preview_side), Image.Resampling.NEAREST
        )
        # Encode to base64 for clean centered HTML render
        buf_prev = io.BytesIO()
        disp.save(buf_prev, format="PNG")
        b64 = base64.b64encode(buf_prev.getvalue()).decode()
        st.markdown(
            f'<div class="preview-box">'
            f'<img src="data:image/png;base64,{b64}" '
            f'style="width:100%;max-width:380px;border-radius:8px;"/>'
            f'<p class="preview-hint">Scan with any QR reader</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # ── Build download PNG ────────────────────────────────────────────────
        dl_canvas = resize_for_download(st.session_state.qr_image, dl_w, dl_h)
        buf_dl = io.BytesIO()
        dl_canvas.save(buf_dl, format="PNG", optimize=True)
        buf_dl.seek(0)

        with placeholder_dl:
            st.download_button(
                label="⬇️  Download PNG",
                data=buf_dl,
                file_name=f"qr_{ql.split()[0].lower()}.png",
                mime="image/png",
                key="dl_png",
            )

        # ── Alt-format exports ────────────────────────────────────────────────
        st.markdown("<br>", unsafe_allow_html=True)
        af1, af2, af3 = st.columns(3)

        with af1:
            if content:
                svg_bytes = generate_svg(content)
                st.download_button(
                    "SVG",
                    data=svg_bytes,
                    file_name="qr_code.svg",
                    mime="image/svg+xml",
                    key="dl_svg",
                )

        with af2:
            # PDF via Pillow (single-page, A4 at 300 dpi)
            pdf_img = resize_for_download(st.session_state.qr_image, 2480, 2480)
            buf_pdf = io.BytesIO()
            pdf_img.convert("RGB").save(buf_pdf, format="PDF", resolution=300)
            buf_pdf.seek(0)
            st.download_button(
                "PDF",
                data=buf_pdf,
                file_name="qr_code.pdf",
                mime="application/pdf",
                key="dl_pdf",
            )

        with af3:
            # EPS via Pillow
            buf_eps = io.BytesIO()
            eps_img = resize_for_download(st.session_state.qr_image, 1000, 1000)
            eps_img.convert("RGB").save(buf_eps, format="EPS")
            buf_eps.seek(0)
            st.download_button(
                "EPS",
                data=buf_eps,
                file_name="qr_code.eps",
                mime="application/postscript",
                key="dl_eps",
            )

        # ── Stats caption ─────────────────────────────────────────────────────
        w, h = st.session_state.qr_image.size
        st.caption(
            f"Preview: {w}×{h} px  ·  "
            f"Download: {dl_w}×{dl_h} px  ·  "
            f"Content type: {active_tab or 'URL'}"
        )

    else:
        st.markdown(
            '<div class="preview-box">'
            '<p style="font-size:3rem;margin:0">🔳</p>'
            '<p class="preview-hint">Your QR code will appear here.<br>'
            'Fill in the content on the left and click <strong>Create QR Code</strong>.</p>'
            '</div>',
            unsafe_allow_html=True,
        )

    st.markdown('</div>', unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(
    "<hr style='margin-top:2rem;border-color:#e0e0e0'>"
    "<p style='text-align:center;color:#9e9e9e;font-size:0.78rem;'>"
    "QR Code Generator Pro · Built with Streamlit & Pillow · No data stored"
    "</p>",
    unsafe_allow_html=True,
)

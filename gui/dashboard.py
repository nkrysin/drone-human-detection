import streamlit as st
from pathlib import Path
from utils import ws_image_stream
import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import pandas as pd

# В Docker контейнере всегда /app, локально - вычисляем
if Path("/app").exists():
    PROJECT_ROOT = Path("/app")
else:
    PROJECT_ROOT = Path(__file__).parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

from config.settings_manager import get_settings, save_settings

BASE_DIR = Path(__file__).parent
ICON_PATH = BASE_DIR / "assets" / "icon.ico"
DATABASE_URL = os.getenv("DATABASE_URL")

settings = get_settings()

# пытаемся подключиться к БД при загрузке страницы
DB_AVAILABLE = False
SessionLocal = None
try:
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    DB_AVAILABLE = True
except Exception as e:
    print(f"Database connection failed: {e}")
    DB_AVAILABLE = False


def get_events(limit: int = 50):
    if not DB_AVAILABLE or not SessionLocal:
        return None, "Database not available"

    try:
        db = SessionLocal()
        query = text(
            """
                SELECT id, source_id, captured_at, detections_count, model_name, saved_path
                FROM events
                ORDER BY captured_at DESC
                LIMIT :limit
            """
        )
        result = db.execute(query, {"limit": limit})

        data = []
        for row in result:
            data.append({
                "ID": row.id,
                "Source": row.source_id,
                "Captured At": row.captured_at.strftime("%Y-%m-%d %H:%M:%S"),
                "Detections": row.detections_count,
                "Model": row.model_name,
                "saved_path": row.saved_path,
            })

        db.close()
        return pd.DataFrame(data), None
    except Exception as e:
        return None, str(e)


st.set_page_config(
    # Title and icon for the browser's tab bar:
    page_title="Veles",
    page_icon=str(ICON_PATH),
    # Make the content take up the width of the page:
    layout="wide",
)

# Header
st.title("👁️ Veles")
st.caption("Real-time video monitoring with live view, detection output, and event history")

st.divider()

# Settings panel
with st.container(border=True):
    st.subheader("⚙️ Notification Settings")

    cols = st.columns(3)

    with cols[0]:
        use_db = st.toggle("💾️ Database Logging", value=settings.get("USE_DB", False), key="use_db_toggle")

    with cols[1]:
        use_telegram = st.toggle("💬 Telegram Notifications", value=settings.get("USE_TELEGRAM", False), key="use_telegram_toggle")

    with cols[2]:
        use_discord = st.toggle("👾 Discord Notifications", value=settings.get("USE_DISCORD", False), key="use_discord_toggle")

    if use_db != settings.get("USE_DB") or use_telegram != settings.get("USE_TELEGRAM") or use_discord != settings.get("USE_DISCORD"):
        new_settings = {
            "USE_DB": use_db,
            "USE_TELEGRAM": use_telegram,
            "USE_DISCORD": use_discord
        }
        if save_settings(new_settings):
            st.success("Settings saved and applied!", icon="✅")
            settings = new_settings
        else:
            st.error("Failed to save settings", icon="❌")


# Stream panel
live_stream, detection_stream = st.columns(2, gap="small")

BACKEND_HOST = os.getenv("BACKEND_HOST", "localhost:8000")

with live_stream.container(border=True):
    st.subheader("📺 Live stream")
    live_placeholder = st.empty()
    ws_image_stream(f"ws://{BACKEND_HOST}/ws/live", height=420)

with detection_stream.container(border=True):
    st.subheader("🚨 Detection stream")
    ws_image_stream(f"ws://{BACKEND_HOST}/ws/detection", height=420)

# detections panel
if use_db and DB_AVAILABLE:
    with st.container(border=True):
        st.subheader("📝 Recorded detections")

        df, error = get_events()

        if error:
            st.error(f"❌ Error: {error}")
        elif df is not None and not df.empty:
            display_df = df.drop(columns=['saved_path'])

            event = st.dataframe(
                display_df,
                width="stretch",
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row"
            )

            if event.selection and len(event.selection.rows) > 0:
                selected_idx = event.selection.rows[0]
                selected_row = df.iloc[selected_idx]
                screenshot_path = selected_row['saved_path']

                st.divider()
                st.subheader(f"🖼️ Screenshot for Event #{selected_row['ID']}")

                if screenshot_path:
                    filename = screenshot_path.replace('\\', '/').split('/')[-1]
                    docker_path = f"/app/notifications/screenshots/{filename}"

                    if os.path.exists(docker_path):
                        st.image(docker_path, use_container_width=True)
                    else:
                        st.warning(f"❌ Screenshot not found: {docker_path}")
                else:
                    st.warning("❌ Screenshot path is empty")
        else:
            st.info("❌ No detections found")
import streamlit.components.v1 as components



def ws_image_stream(ws_url: str, height: int = 360):
    html = f"""
    <style>
      body {{
        margin: 0;
        padding: 0;
        overflow: hidden;
      }}
    </style>
    <div style="width:100%; height:420px; overflow:hidden; background:#111; border-radius:10px; position:relative; box-sizing:border-box;">
      <img id="frame" style="width:100%; height:100%; object-fit:contain;" />
      <div id="status" style="position:absolute; left:12px; top:10px; color:#ddd; font:12px/1.2 sans-serif;
                              background:rgba(0,0,0,.45); padding:6px 8px; border-radius:8px;">
        Connecting…
      </div>
    </div>

    <script>
      (function() {{
        const wsUrl = "{ws_url}";
        const img = document.getElementById("frame");
        const status = document.getElementById("status");
        let ws = null;
        let lastObjectUrl = null;

        function setStatus(text) {{
          status.textContent = text;
        }}

        function connect() {{
          setStatus("Connecting…");
          ws = new WebSocket(wsUrl);
          ws.binaryType = "blob";

          ws.onopen = () => setStatus("Connected");
          ws.onmessage = (e) => {{
            const url = URL.createObjectURL(e.data);
            img.src = url;

            if (lastObjectUrl) URL.revokeObjectURL(lastObjectUrl);
            lastObjectUrl = url;
          }};
          ws.onerror = () => setStatus("Error");
          ws.onclose = () => {{
            setStatus("Disconnected - reconnecting…");
            setTimeout(connect, 1000);
          }};
        }}

        connect();
      }})();
    </script>
    """
    components.html(html, height=height, scrolling=False)
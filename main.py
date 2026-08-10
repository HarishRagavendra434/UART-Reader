import time
import re
from datetime import datetime

import streamlit as st
import serial
from serial.tools import list_ports
import pandas as pd
import plotly.graph_objects as go


st.set_page_config(
    page_title="UART Live Dashboard",
    page_icon="📡",
    layout="wide"
)


if "serial_connection" not in st.session_state:
    st.session_state.serial_connection = None

if "uart_data" not in st.session_state:
    st.session_state.uart_data = []

if "connected_port" not in st.session_state:
    st.session_state.connected_port = None


def get_available_ports():

    ports = list_ports.comports()

    port_list = []

    for port in ports:

        description = port.description

        if not description or description == "n/a":
            description = "Serial Device"

        port_list.append(
            {
                "label": f"{port.device} — {description}",
                "value": port.device
            }
        )

    return port_list


st.markdown(
    """
    <style>

    .stApp {
        background:
        radial-gradient(
            circle at 80% 10%,
            #263b73 0%,
            transparent 25%
        ),
        #07111f;
    }

    .main-title {
        color: #38bdf8;
        font-size: 38px;
        font-weight: bold;
        margin-bottom: 0;
    }

    .subtitle {
        color: #94a3b8;
        font-size: 17px;
        margin-top: 5px;
    }

    .card {
        background: #111c2e;
        border: 1px solid #263449;
        border-radius: 15px;
        padding: 20px;
        margin-bottom: 15px;
    }

    .card-title {
        color: #94a3b8;
        font-size: 13px;
        font-weight: bold;
    }

    .card-value {
        color: #38bdf8;
        font-size: 25px;
        font-weight: bold;
        margin-top: 8px;
    }

    .connected {
        color: #22c55e;
    }

    .disconnected {
        color: #ef4444;
    }

    .terminal {
        background: #020617;
        color: #22c55e;
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 20px;
        height: 300px;
        overflow-y: auto;
        font-family: Consolas, monospace;
        white-space: pre-wrap;
    }

    </style>
    """,
    unsafe_allow_html=True
)


st.markdown(
    '<p class="main-title">📡 UART LIVE DASHBOARD</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="subtitle">Real-Time Serial Communication Monitor</p>',
    unsafe_allow_html=True
)

st.divider()


st.subheader("🔌 UART Configuration")

port_options = get_available_ports()

if port_options:

    port_labels = [
        item["label"]
        for item in port_options
    ]

    selected_label = st.selectbox(
        "Available COM / Bluetooth Serial Ports",
        port_labels
    )

    selected_port = next(
        item["value"]
        for item in port_options
        if item["label"] == selected_label
    )

else:

    st.warning(
        "⚠️ No serial ports detected. "
        "Connect your Arduino, ESP32, STM32, USB-UART, "
        "or Bluetooth serial device."
    )

    selected_port = None


baud_rate = st.selectbox(
    "⚡ Baud Rate",
    [
        9600,
        19200,
        38400,
        57600,
        115200
    ],
    index=4
)


col1, col2 = st.columns(2)

with col1:

    connect_button = st.button(
        "🔌 Connect",
        use_container_width=True
    )

with col2:

    disconnect_button = st.button(
        "🔴 Disconnect",
        use_container_width=True
    )


if connect_button:

    if selected_port is None:

        st.error(
            "Please select an available COM port."
        )

    else:

        try:

            if (
                st.session_state.serial_connection
                and
                st.session_state.serial_connection.is_open
            ):

                st.session_state.serial_connection.close()

            st.session_state.serial_connection = serial.Serial(
                port=selected_port,
                baudrate=baud_rate,
                timeout=0.1
            )

            st.session_state.connected_port = selected_port

            st.success(
                f"Connected to {selected_port} "
                f"at {baud_rate} baud."
            )

        except Exception as error:

            st.error(
                f"Connection failed: {error}"
            )


if disconnect_button:

    if st.session_state.serial_connection:

        try:
            st.session_state.serial_connection.close()
        except:
            pass

    st.session_state.serial_connection = None
    st.session_state.connected_port = None

    st.info("UART disconnected.")


st.divider()


if (
    st.session_state.serial_connection
    and
    st.session_state.serial_connection.is_open
):

    connection_text = "CONNECTED"
    connection_class = "connected"

else:

    connection_text = "DISCONNECTED"
    connection_class = "disconnected"


latest_data = "Waiting..."

if st.session_state.uart_data:

    latest_data = st.session_state.uart_data[-1]["message"]


col1, col2, col3 = st.columns(3)


with col1:

    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">
                🔌 CONNECTION STATUS
            </div>

            <div class="card-value {connection_class}">
                {connection_text}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


with col2:

    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">
                📨 MESSAGES RECEIVED
            </div>

            <div class="card-value">
                {len(st.session_state.uart_data)}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


with col3:

    display_latest = str(latest_data)[:45]

    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">
                📥 LATEST DATA
            </div>

            <div class="card-value">
                {display_latest}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


st.subheader("📜 UART Terminal")


terminal_text = ""

for item in st.session_state.uart_data:

    terminal_text += (
        f"[{item['time']}]  "
        f"{item['message']}\n"
    )


if not terminal_text:

    terminal_text = "Waiting for UART data..."


st.markdown(
    f"""
    <div class="terminal">
        {terminal_text}
    </div>
    """,
    unsafe_allow_html=True
)


st.subheader("📈 Live UART Data")


x_values = []
y_values = []


for index, item in enumerate(
    st.session_state.uart_data,
    start=1
):

    numbers = re.findall(
        r"[-+]?\d*\.\d+|\d+",
        item["message"]
    )

    if numbers:

        try:
            value = float(numbers[0])
        except:
            value = 0

    else:

        value = 0

    x_values.append(index)
    y_values.append(value)


figure = go.Figure()


figure.add_trace(
    go.Scatter(
        x=x_values,
        y=y_values,
        mode="lines+markers",
        name="UART Value",
        line={
            "width": 3
        },
        marker={
            "size": 7
        }
    )
)


figure.update_layout(
    template="plotly_dark",
    title="Real-Time UART Data",
    xaxis_title="Message Number",
    yaxis_title="Detected Value",
    paper_bgcolor="#111c2e",
    plot_bgcolor="#020617",
    font={
        "color": "#cbd5e1"
    }
)


st.plotly_chart(
    figure,
    use_container_width=True
)


if st.session_state.uart_data:

    df = pd.DataFrame(
        st.session_state.uart_data
    )

    csv_data = df.to_csv(
        index=False
    )

    st.download_button(
        label="💾 Download UART Data",
        data=csv_data,
        file_name="uart_data.csv",
        mime="text/csv"
    )


if (
    st.session_state.serial_connection
    and
    st.session_state.serial_connection.is_open
):

    try:

        ser = st.session_state.serial_connection

        while ser.in_waiting:

            message = ser.readline().decode(
                "utf-8",
                errors="ignore"
            ).strip()

            if message:

                timestamp = datetime.now().strftime(
                    "%H:%M:%S"
                )

                st.session_state.uart_data.append(
                    {
                        "time": timestamp,
                        "message": message
                    }
                )

                if len(st.session_state.uart_data) > 100:

                    st.session_state.uart_data.pop(0)

    except Exception as error:

        st.error(
            f"UART reading error: {error}"
        )


if (
    st.session_state.serial_connection
    and
    st.session_state.serial_connection.is_open
):

    time.sleep(0.5)
    st.rerun()
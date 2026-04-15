import os
import fitparse
import pandas as pd
import streamlit as st
import altair as alt
from collections import Counter


def get_fitfile():
    uploaded_file = st.file_uploader("Upload a .fit file", type=["fit"])
    if uploaded_file is None:
        st.info("Please upload a .fit file to continue.")
        st.stop()

    # Read the uploaded file as bytes
    fitfile = fitparse.FitFile(uploaded_file)
    return fitfile, uploaded_file.name


def get_data_message_counts(fitfile):
    message_counter = Counter()
    for message in fitfile.get_messages():
        message_counter[message.name] += 1
    return message_counter


def get_data_message_records(fitfile, data_message_name):
    """Return a DataFrame of all records for a given DataMessage name, only columns with data."""
    records = []
    for message in fitfile.get_messages(data_message_name):
        record = {field.name: field.value for field in message.fields}
        records.append(record)
    if not records:
        return None

    df = pd.DataFrame(records)

    # Drop columns with all NaN values
    df = df.dropna(axis=1, how="all")
    return df


def main():
    st.title("FIT File DataMessage Overview")
    fitfile, fit_filename = get_fitfile()
    st.write(f"**Loaded file:** {fit_filename}")

    # Get file size in bytes (Streamlit Cloud compatible)
    file_size = None
    if hasattr(fitfile._file, "size"):
        file_size = fitfile._file.size
    else:
        try:
            file_size = len(fitfile._file.getvalue())
        except Exception:
            file_size = 0

    # Get total number of records (all messages)
    total_records = sum(1 for _ in fitfile.get_messages())
    st.info(f"Total records: {total_records:,} | File size: {file_size:,} bytes")
    message_counter = get_data_message_counts(fitfile)
    if not message_counter:
        st.warning("No DataMessages found in the file.")
        return

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Activity Summary", "Activity Chart", "Map View", "DataMessages"]
    )
    with tab1:
        st.header("Activity Summary")

        # Get the 'record' DataMessage as a DataFrame
        df_record = get_data_message_records(fitfile, "record")
        total_distance_miles = None
        avg_pace_per_mile = None
        avg_pace_per_mile_str = None
        if df_record is not None and not df_record.empty:

            # Total distance (meters to miles)
            if "distance" in df_record.columns:
                total_distance_m = df_record["distance"].dropna().max()
                if total_distance_m:
                    total_distance_miles = total_distance_m / 1609.344

            # Average pace (min/mile)
            if (
                "enhanced_speed" in df_record.columns
                and not df_record["enhanced_speed"].dropna().empty
            ):
                avg_speed = df_record["enhanced_speed"].dropna().mean()  # m/s
                if avg_speed > 0:
                    avg_pace_per_mile = (
                        26.8224 / avg_speed
                    )  # min/mile (1 mile = 1609.344m)
                    mins = int(avg_pace_per_mile)
                    secs = int(round((avg_pace_per_mile - mins) * 60))
                    avg_pace_per_mile_str = f"{mins}:{secs:02d} / mi"
        st.metric(
            "Total Distance (mi)",
            f"{total_distance_miles:.2f}" if total_distance_miles else "N/A",
        )
        st.metric(
            "Average Pace (min/mi)",
            avg_pace_per_mile_str if avg_pace_per_mile_str else "N/A",
        )

    with tab2:
        st.header("Activity Chart")
        df_record = get_data_message_records(fitfile, "record")
        if df_record is not None and not df_record.empty:

            # Calculate elapsed time if timestamp is present
            x_fields = []
            if "distance" in df_record.columns:
                x_fields.append("distance")
            if "timestamp" in df_record.columns:

                # Convert timestamp to elapsed seconds
                df_record = df_record.copy()
                df_record["timestamp"] = pd.to_datetime(df_record["timestamp"])
                df_record = df_record.sort_values("timestamp")

                # Convert UTC timestamp to local timezone (US/Eastern)
                try:
                    df_record["timestamp_local"] = (
                        df_record["timestamp"]
                        .dt.tz_localize("UTC")
                        .dt.tz_convert("US/Eastern")
                    )
                except Exception:
                    df_record["timestamp_local"] = df_record["timestamp"]
                x_fields.append("timestamp_local")
                df_record["elapsed_time"] = (
                    df_record["timestamp"] - df_record["timestamp"].iloc[0]
                ).dt.total_seconds() / 60.0
                x_fields.append("elapsed_time")

            # Available fields for y-axis
            y_fields = [
                col
                for col in [
                    "enhanced_speed",
                    "enhanced_altitude",
                    "step_length",
                    "heart_rate",
                ]
                if col in df_record.columns
            ]
            if not y_fields or not x_fields:
                st.warning("Not enough data to plot chart.")
            else:
                y1_axis = st.selectbox("Y1 Axis (left)", y_fields, index=0, key="y1")
                y2_axis = st.selectbox(
                    "Y2 Axis (right, optional)", ["None"] + y_fields, index=0, key="y2"
                )
                x_axis = st.selectbox("X Axis", x_fields, index=0, key="x")
                cols = [x_axis, y1_axis]
                y_names = [y1_axis]
                if y2_axis != "None" and y2_axis != y1_axis:
                    cols.append(y2_axis)
                    y_names.append(y2_axis)
                chart_df = df_record[cols].dropna()

                # Convert distance to miles if selected
                if x_axis == "distance":
                    chart_df = chart_df.copy()
                    chart_df["distance"] = chart_df["distance"] / 1609.344
                    x_label = "Distance (mi)"
                elif x_axis == "elapsed_time":
                    x_label = "Elapsed Time (min)"
                elif x_axis == "timestamp_local":
                    x_label = "Local Time"
                else:
                    x_label = x_axis.capitalize()

                if len(y_names) == 2:
                    y1_label = y1_axis.replace("_", " ").capitalize()
                    y2_label = y2_axis.replace("_", " ").capitalize()
                    base = (
                        alt.Chart(chart_df)
                        .mark_line()
                        .encode(
                            x=alt.X(x_axis, title=x_label),
                            y=alt.Y(y1_axis, axis=alt.Axis(title=y1_label)),
                            color=alt.value("#1f77b4"),
                            tooltip=[x_axis, y1_axis],
                        )
                    )
                    line2 = (
                        alt.Chart(chart_df)
                        .mark_line()
                        .encode(
                            x=alt.X(x_axis, title=x_label),
                            y=alt.Y(
                                y2_axis,
                                axis=alt.Axis(title=y2_label, orient="right"),
                                scale=alt.Scale(zero=False),
                            ),
                            color=alt.value("#ff7f0e"),
                            tooltip=[x_axis, y2_axis],
                        )
                    )
                    chart = (
                        alt.layer(
                            base,
                            line2,
                        )
                        .resolve_scale(y="independent")
                        .properties(
                            title=alt.TitleParams(
                                text=" ",
                                subtitle=f"Blue: {y1_label}   Orange: {y2_label}",
                                anchor="start",
                            )
                        )
                    )
                    st.altair_chart(chart, use_container_width=True)
                else:
                    plot_df = chart_df.rename(columns={y1_axis: "Value"})
                    y_axis = alt.Y(
                        "Value",
                        axis=alt.Axis(title=y1_axis.replace("_", " ").capitalize()),
                    )
                    color_axis = alt.ColorValue("#1f77b4")
                    tooltip = [x_axis, "Value"]
                    chart = (
                        alt.Chart(plot_df)
                        .mark_line()
                        .encode(
                            x=alt.X(x_axis, title=x_label),
                            y=y_axis,
                            color=color_axis,
                            tooltip=tooltip,
                        )
                        .properties(
                            title=alt.TitleParams(
                                text=" ",
                                subtitle=f"Blue: {y1_axis.replace('_', ' ').capitalize()}",
                                anchor="start",
                            )
                        )
                    )
                    st.altair_chart(chart, use_container_width=True)
        else:
            st.warning("No 'record' DataMessage found or it contains no data.")

    with tab3:
        st.header("Activity Route Map")

        # Get the 'record' DataMessage as a DataFrame
        df_record = get_data_message_records(fitfile, "record")
        if df_record is not None and not df_record.empty:

            # Try to convert lat/lon if in semicircles
            def semicircles_to_degrees(val):
                if val is None:
                    return None
                try:
                    return float(val) * (180.0 / 2**31)
                except Exception:
                    return None

            if (
                "position_lat" in df_record.columns
                and "position_long" in df_record.columns
            ):

                # Convert if values look like semicircles (large ints)
                if abs(df_record["position_lat"].dropna().astype(float)).max() > 90:
                    df_record["lat"] = df_record["position_lat"].apply(
                        semicircles_to_degrees
                    )
                    df_record["lon"] = df_record["position_long"].apply(
                        semicircles_to_degrees
                    )
                else:
                    df_record["lat"] = df_record["position_lat"]
                    df_record["lon"] = df_record["position_long"]

                # Drop rows with missing lat/lon
                df_map = df_record.dropna(subset=["lat", "lon"])
                if not df_map.empty:
                    import pydeck as pdk

                    # Prepare path for PathLayer: assign path only to the first row
                    df_map_sorted = df_map.sort_values(
                        by=df_record.columns[0]
                    )  # sort by first column (likely timestamp)
                    path = df_map_sorted[["lon", "lat"]].values.tolist()
                    df_path = df_map_sorted.head(1).copy()
                    df_path["path"] = [path]

                    # Deck with both layers
                    deck = pdk.Deck(
                        map_provider="osm",
                        map_style=None,
                        initial_view_state=pdk.ViewState(
                            latitude=df_map["lat"].mean(),
                            longitude=df_map["lon"].mean(),
                            zoom=14,
                            pitch=0,
                        ),
                        layers=[
                            pdk.Layer(
                                "PathLayer",
                                data=df_path,
                                get_path="path",
                                get_width=4,
                                get_color=[0, 0, 255],
                                width_min_pixels=2,
                            ),
                        ],
                    )
                    st.pydeck_chart(deck)
                else:
                    st.warning("No valid GPS data to plot.")
            else:
                st.warning(
                    "No GPS fields (position_lat/position_long) found in 'record' DataMessage."
                )
        else:
            st.warning("No 'record' DataMessage found or it contains no data.")

    with tab4:
        st.subheader("DataMessages")
        hide_unknown = st.checkbox("Hide unknown_ DataMessages", value=True)
        message_counter = get_data_message_counts(fitfile)
        if not message_counter:
            st.warning("No DataMessages found in the file.")
            return

        # Optionally filter out unknown_ DataMessages
        items = [
            (name, count)
            for name, count in sorted(message_counter.items())
            if not (hide_unknown and name.startswith("unknown_"))
        ]
        if not items:
            st.info("No DataMessages to display with current filter.")
        for name, count in items:
            expander_label = f"{name}  ({count} records)"
            with st.expander(expander_label, expanded=False):
                df = get_data_message_records(fitfile, name)
                if df is not None and not df.empty:
                    st.dataframe(df, use_container_width=True)
                else:
                    st.caption("No data available for this DataMessage.")


if __name__ == "__main__":
    main()

# Garmin Running Data Streamlit Overview

This project is a Streamlit web application for visualizing and exploring running activity data exported from Garmin devices. It is designed as a portfolio project to showcase data processing, visualization, and interactive dashboard skills using Python and Streamlit.

## Features

- **Format Support:** Reads and processes activity files in FIT formats.
- **Interactive Dashboard:** Uses Streamlit to provide an interactive web interface for exploring running metrics.
- **Data Visualization:** Plots key metrics such as pace, heart rate, elevation, and route maps.
- **Modular Code:** Organized for easy extension and adaptation to other activity data or visualization needs.

## Live Demo

Check out the live demo of this Streamlit app here:

[fit-file-data-explorer Streamlit App](https://fit-file-data-explorer-nhb2s8klwvjdsfiq9tvs9n.streamlit.app/)

## Project Structure

```
requirements.txt           # Python dependencies
src/
  fit_streamlit_overview.py  # Main Streamlit app
```

## Getting Started

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd garmin-running
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the Streamlit app:**
   ```bash
   streamlit run src/fit_streamlit_overview.py
   ```

## Example Visualizations
- Pace and heart rate over time
- Elevation profiles
- Interactive route maps

## About
This project demonstrates:
- Data ingestion and cleaning from multiple file formats
- Building interactive dashboards with Streamlit
- Data visualization with Python libraries

**Author:** Eric R.

---

*This project is intended for demonstration purposes to explore .fit files generated from activity services like garmin connect or strava.*

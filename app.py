
import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import re
from pathlib import Path

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="PhonePe Pulse Analytics",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_FOLDER = Path(__file__).resolve().parent

PURPLE = "#5F259F"
LIGHT_PURPLE = "#EDE5F6"

# ==================================================
# 2. PROFESSIONAL DESIGN
# ==================================================

st.markdown("""
<style>
.stApp {
    background-color: #F6F5FA;
}
[data-testid="stHeader"] {
    background-color: #F6F5FA;
}
.main-title {
    background: linear-gradient(110deg, #4B1B80, #7B3FC6);
    padding: 27px 30px;
    border-radius: 14px;
    color: white;
    margin-bottom: 25px;
}
.main-title h1 {
    color: white;
    font-size: 30px;
    margin: 0;
}
.main-title p {
    color: #E9DDF5;
    font-size: 14px;
    margin: 8px 0 0 0;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #E9E5EF;
    box-shadow: 0 2px 8px rgba(50,30,80,0.04);
}
div[data-testid="stMetricLabel"] {
    color: #777080;
}
div[data-testid="stMetricValue"] {
    color: #5F259F;
}
h1, h2, h3 {
    color: #302344;
}
section[data-testid="stSidebar"] {
    background-color: white;
    border-right: 1px solid #E9E5EF;
}
div[data-testid="stExpander"] {
    background-color: white;
    border-radius: 9px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. HEADER
# ==================================================

st.markdown("""
<div class="main-title">
    <h1>📱 PhonePe Pulse Analytics</h1>
    <p>INDIA'S DIGITAL PAYMENTS LANDSCAPE | 2018–2022</p>
</div>
""", unsafe_allow_html=True)

# ==================================================
# 4. LOAD DATA
# ==================================================

@st.cache_data
def load_datasets():

    datasets = {}
    found_files = []

    if not DATA_FOLDER.exists():
        return datasets, found_files

    for file in DATA_FOLDER.rglob("*"):

        if not file.is_file():
            continue

        if file.suffix.lower() not in [
            ".xlsx", ".xls", ".xlsm", ".csv"
        ]:
            continue

        found_files.append(str(file.relative_to(DATA_FOLDER)))

        try:
            if file.suffix.lower() in [".xlsx", ".xls", ".xlsm"]:

                excel = pd.ExcelFile(file)

                for sheet in excel.sheet_names:
                    key = file.stem

                    if len(excel.sheet_names) > 1:
                        key = f"{file.stem} - {sheet}"

                    datasets[key] = pd.read_excel(
                        file, sheet_name=sheet
                    )

            elif file.suffix.lower() == ".csv":

                datasets[file.stem] = pd.read_csv(file)

        except Exception as e:
            st.warning(f"Could not read {file.name}: {e}")

    return datasets, found_files


# Diagnostic information
st.subheader("Deployment Diagnostics")

st.write("App folder:")
st.code(str(DATA_FOLDER))

if DATA_FOLDER.exists():

    folder_files = [
        f.name for f in DATA_FOLDER.iterdir()
    ]

    st.write("Files in app folder:")
    st.code(
        "\n".join(folder_files)
        if folder_files
        else "Folder is empty"
    )

datasets, found_files = load_datasets()

st.write("Supported files detected:")
st.code(
    "\n".join(found_files)
    if found_files
    else "No CSV or Excel files detected"
)

if not datasets:
    st.error("No Excel or CSV datasets found.")
    st.stop()

st.success(f"{len(datasets)} datasets loaded successfully!")


# ==================================================
# 5. IDENTIFY DATASETS
# ==================================================

def find_dataset(keyword):

    for name, df in datasets.items():
        if keyword.lower() in name.lower():
            return df.copy()

    return pd.DataFrame()


def clean_columns(df):

    if df.empty:
        return df

    df.columns = [
        str(col).strip().lower()
        for col in df.columns
    ]

    return df.loc[
        :, ~df.columns.str.startswith("unnamed")
    ]


txn_df = clean_columns(find_dataset("aggregated_transaction"))
user_df = clean_columns(find_dataset("aggregated_user"))
map_txn_df = clean_columns(find_dataset("map_transaction"))
map_user_df = clean_columns(find_dataset("map_user"))


for col in ["year", "quarter", "trans_counts", "amount"]:
    if col in txn_df.columns:
        txn_df[col] = pd.to_numeric(
            txn_df[col], errors="coerce"
        )

for col in ["year", "quarter", "user_counts", "percentage"]:
    if col in user_df.columns:
        user_df[col] = pd.to_numeric(
            user_df[col], errors="coerce"
        )


# ==================================================
# 6. SIDEBAR
# ==================================================

st.sidebar.markdown("## 📱 PhonePe Pulse")
st.sidebar.caption("DIGITAL PAYMENTS ANALYTICS")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "Transaction Analysis",
        "Geographical Analysis",
        "User Analysis",
        "Data Explorer"
    ]
)

st.sidebar.divider()
st.sidebar.success(f"{len(datasets)} datasets loaded")


# ==================================================
# 7. FILTERS
# ==================================================

if not txn_df.empty and "year" in txn_df.columns:

    years = sorted(txn_df["year"].dropna().unique().tolist())

    selected_years = st.sidebar.multiselect(
        "Select Year",
        years,
        default=years
    )

    quarters = sorted(
        txn_df["quarter"].dropna().unique().tolist()
    )

    selected_quarters = st.sidebar.multiselect(
        "Select Quarter",
        quarters,
        default=quarters
    )

    filtered_txn = txn_df[
        txn_df["year"].isin(selected_years)
        & txn_df["quarter"].isin(selected_quarters)
    ].copy()

else:
    selected_years = []
    selected_quarters = []
    filtered_txn = txn_df.copy()


if not user_df.empty and "year" in user_df.columns:

    filtered_user = user_df[
        user_df["year"].isin(selected_years)
    ].copy()

    if "quarter" in filtered_user.columns:
        filtered_user = filtered_user[
            filtered_user["quarter"].isin(selected_quarters)
        ]

else:
    filtered_user = user_df.copy()


# ==================================================
# 8. CHART STYLE
# ==================================================

def style_chart(fig, height=380):

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=35, b=15),
        font=dict(family="Arial", color="#40364D"),
        paper_bgcolor="white",
        plot_bgcolor="white"
    )

    return fig


# ==================================================
# 9. OVERVIEW
# ==================================================

if page == "Overview":

    st.subheader("Executive Overview")
    st.caption("A consolidated view of India's digital payment ecosystem.")

    if filtered_txn.empty:

        st.warning("No transaction records available.")

    else:

        total_transactions = filtered_txn["trans_counts"].sum()
        total_amount = filtered_txn["amount"].sum()
        total_states = filtered_txn["states"].nunique()
        total_categories = filtered_txn["trans_type"].nunique()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Transactions", f"{total_transactions:,.0f}")
        c2.metric("Transaction Value", f"₹{total_amount / 1e7:,.2f} Cr")
        c3.metric("States / UTs", f"{total_states}")
        c4.metric("Transaction Categories", f"{total_categories}")

        st.divider()

        left, right = st.columns(2)

        with left:

            st.markdown("### Transaction Growth")

            yearly = (
                filtered_txn.groupby("year", as_index=False)
                ["trans_counts"].sum()
            )

            fig = px.line(
                yearly,
                x="year",
                y="trans_counts",
                markers=True,
                color_discrete_sequence=[PURPLE],
                labels={
                    "year": "Year",
                    "trans_counts": "Transactions"
                }
            )

            fig.update_traces(line=dict(width=3))
            style_chart(fig)

            st.plotly_chart(fig, use_container_width=True)

        with right:

            st.markdown("### Top 10 States")

            state_data = (
                filtered_txn.groupby("states", as_index=False)
                ["trans_counts"].sum()
                .nlargest(10, "trans_counts")
                .sort_values("trans_counts")
            )

            fig = px.bar(
                state_data,
                x="trans_counts",
                y="states",
                orientation="h",
                color_discrete_sequence=[PURPLE],
                labels={
                    "states": "State",
                    "trans_counts": "Transactions"
                }
            )

            style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Transaction Category Distribution")

        category = (
            filtered_txn.groupby("trans_type", as_index=False)
            ["trans_counts"].sum()
        )

        fig = px.pie(
            category,
            names="trans_type",
            values="trans_counts",
            hole=0.55,
            color_discrete_sequence=px.colors.sequential.Purples
        )

        style_chart(fig, 400)
        st.plotly_chart(fig, use_container_width=True)


# ==================================================
# 10. TRANSACTION ANALYSIS
# ==================================================

elif page == "Transaction Analysis":

    st.subheader("Transaction Analysis")
    st.caption("Understand transaction volume, value and payment categories.")

    if filtered_txn.empty:

        st.warning("No transaction data available.")

    else:

        left, right = st.columns(2)

        category = (
            filtered_txn.groupby("trans_type", as_index=False)
            ["trans_counts"].sum()
            .sort_values("trans_counts", ascending=False)
        )

        with left:

            st.markdown("### Transactions by Category")

            fig = px.bar(
                category,
                x="trans_type",
                y="trans_counts",
                color_discrete_sequence=[PURPLE],
                labels={
                    "trans_type": "Transaction Type",
                    "trans_counts": "Transaction Count"
                }
            )

            style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        with right:

            st.markdown("### Category Distribution")

            fig = px.pie(
                category,
                names="trans_type",
                values="trans_counts",
                hole=0.5,
                color_discrete_sequence=px.colors.sequential.Purples
            )

            style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Transaction Amount by Year")

        yearly_amount = (
            filtered_txn.groupby("year", as_index=False)
            ["amount"].sum()
        )

        fig = px.bar(
            yearly_amount,
            x="year",
            y="amount",
            color_discrete_sequence=[PURPLE],
            labels={
                "year": "Year",
                "amount": "Transaction Amount (₹)"
            }
        )

        style_chart(fig)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Quarterly Transaction Trend")

        quarterly = (
            filtered_txn.groupby(
                ["year", "quarter"], as_index=False
            )["trans_counts"].sum()
        )

        quarterly["Period"] = (
            quarterly["year"].astype(int).astype(str)
            + " Q"
            + quarterly["quarter"].astype(int).astype(str)
        )

        fig = px.line(
            quarterly,
            x="Period",
            y="trans_counts",
            markers=True,
            color_discrete_sequence=[PURPLE]
        )

        style_chart(fig)
        st.plotly_chart(fig, use_container_width=True)


# ==================================================
# 11. GEOGRAPHICAL ANALYSIS - INDIA MAP
# ==================================================

elif page == "Geographical Analysis":

    st.subheader("Geographical Analysis")
    st.caption("Explore state-wise digital payment activity across India.")

    if filtered_txn.empty:

        st.warning("No geographical transaction data available.")

    else:

        state_data = (
            filtered_txn.groupby("states", as_index=False)
            .agg(
                Transactions=("trans_counts", "sum"),
                Amount=("amount", "sum")
            )
        )

        st.markdown("### India – State-wise Transaction Activity")

        try:

            # Download India state boundary GeoJSON
            geo_url = (
                "https://raw.githubusercontent.com/geohacker/india/"
                "master/state/india_state.geojson"
            )

            response = requests.get(
                geo_url,
                timeout=20
            )
            response.raise_for_status()

            geojson = response.json()

            # Find state name property
            properties = geojson["features"][0]["properties"]

            possible_fields = [
                "NAME_1", "name", "st_nm",
                "STATE", "State", "NAME_1_"
            ]

            name_field = next(
                (key for key in possible_fields if key in properties),
                None
            )

            if name_field is None:
                name_field = next(
                    (
                        key for key, value in properties.items()
                        if isinstance(value, str)
                        and not key.lower().endswith("id")
                    ),
                    None
                )

            if name_field is None:
                raise ValueError("State name field not found.")

            # Normalize names to match PhonePe and map states
            def normalize_state(name):

                name = str(name).lower().strip()
                name = name.replace("&", "and")
                name = re.sub(r"[^a-z0-9]", "", name)

                aliases = {
                    "orissa": "odisha",
                    "uttaranchal": "uttarakhand",
                    "nctofdelhi": "delhi",
                    "delhi": "delhi",
                    "andamanandnicobar": "andamanandnicobarislands",
                    "andamanandnicobarislands": "andamanandnicobarislands",
                    "dadraandnagarhaveli": "dadraandnagarhavelianddamananddiu",
                    "damananddiu": "dadraandnagarhavelianddamananddiu",
                    "dadraandnagarhavelianddamananddiu": "dadraandnagarhavelianddamananddiu",
                    "jammukashmir": "jammuandkashmir",
                    "jammuandkashmir": "jammuandkashmir"
                }

                return aliases.get(name, name)

            # Aggregate PhonePe values by normalized state
            state_data["match_key"] = (
                state_data["states"].apply(normalize_state)
            )

            metrics = (
                state_data.groupby("match_key")
                [["Transactions", "Amount"]]
                .sum()
                .to_dict("index")
            )

            # Add a unique map key to every map feature.
            # This ensures every map polygon has a matching row.
            map_rows = []

            for index, feature in enumerate(geojson["features"]):

                geo_state = feature["properties"].get(name_field)

                if not geo_state:
                    continue

                match_key = normalize_state(geo_state)

                values = metrics.get(
                    match_key,
                    {"Transactions": 0, "Amount": 0}
                )

                map_key = str(index)

                feature["properties"]["map_key"] = map_key

                map_rows.append({
                    "map_key": map_key,
                    "State": geo_state,
                    "Transactions": values["Transactions"],
                    "Amount": values["Amount"]
                })

            map_df = pd.DataFrame(map_rows)

            if map_df.empty:
                raise ValueError("No map features were found.")

            # Interactive India map
            fig = px.choropleth(
                map_df,
                geojson=geojson,
                locations="map_key",
                featureidkey="properties.map_key",
                color="Transactions",
                hover_name="State",
                hover_data={
                    "Transactions": ":,.0f",
                    "Amount": ":,.0f",
                    "map_key": False
                },
                color_continuous_scale=[
                    "#F0E7F8",
                    "#D8C1EB",
                    "#B18BD4",
                    "#8751B8",
                    "#5F259F",
                    "#35105D"
                ],
                labels={
                    "Transactions": "Total Transactions",
                    "Amount": "Transaction Amount (₹)"
                }
            )

            fig.update_geos(
                fitbounds="locations",
                visible=False,
                projection_type="mercator"
            )

            fig.update_layout(
                height=650,
                margin=dict(l=0, r=0, t=20, b=0),
                paper_bgcolor="white",
                geo=dict(
                    bgcolor="white",
                    showframe=False,
                    showcoastlines=False
                ),
                coloraxis_colorbar=dict(
                    title="Transactions"
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={"displayModeBar": True}
            )

            matched_states = sum(
                1 for key in metrics
                if key in set(
                    map(
                        normalize_state,
                        map_df["State"].tolist()
                    )
                )
            )

            st.caption(
                f"Map boundaries: {len(map_df)} | "
                f"PhonePe states matched: {matched_states}"
            )

        except Exception as e:

            st.error(
                f"India map could not be loaded: {e}"
            )

            st.info(
                "Check your internet connection. "
                "The map requires the India GeoJSON boundary file."
            )

        # State comparison charts
        left, right = st.columns(2)

        with left:

            st.markdown("### Top States by Transactions")

            st.dataframe(
                state_data.nlargest(10, "Transactions")[
                    ["states", "Transactions"]
                ],
                use_container_width=True,
                hide_index=True
            )

        with right:

            st.markdown("### Top States by Transaction Value")

            st.dataframe(
                state_data.nlargest(10, "Amount")[
                    ["states", "Amount"]
                ],
                use_container_width=True,
                hide_index=True
            )

        if not map_txn_df.empty:

            st.markdown("### District Dataset")

            st.write("Available columns:", list(map_txn_df.columns))

            st.dataframe(
                map_txn_df.head(10),
                use_container_width=True
            )


# ==================================================
# 12. USER ANALYSIS
# ==================================================

elif page == "User Analysis":

    st.subheader("User Analysis")
    st.caption("Explore mobile device brands and PhonePe user distribution.")

    if filtered_user.empty:

        st.warning("No aggregated user data available.")

    else:

        total_users = filtered_user["user_counts"].sum()
        total_brands = filtered_user["brand"].nunique()

        c1, c2 = st.columns(2)

        c1.metric("Device User Records", f"{total_users:,.0f}")
        c2.metric("Device Brands", f"{total_brands}")

        st.divider()

        brand_data = (
            filtered_user.groupby("brand", as_index=False)
            ["user_counts"].sum()
            .sort_values("user_counts", ascending=False)
        )

        left, right = st.columns(2)

        with left:

            st.markdown("### Device Brand Distribution")

            fig = px.pie(
                brand_data,
                names="brand",
                values="user_counts",
                hole=0.55,
                color_discrete_sequence=px.colors.sequential.Purples
            )

            style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        with right:

            st.markdown("### Users by Device Brand")

            fig = px.bar(
                brand_data.sort_values("user_counts"),
                x="user_counts",
                y="brand",
                orientation="h",
                color_discrete_sequence=[PURPLE]
            )

            style_chart(fig)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Device Brand Trend by Year")

        yearly_brand = (
            filtered_user.groupby(
                ["year", "brand"], as_index=False
            )["user_counts"].sum()
        )

        fig = px.line(
            yearly_brand,
            x="year",
            y="user_counts",
            color="brand",
            markers=True,
            color_discrete_sequence=px.colors.sequential.Purples
        )

        style_chart(fig, 450)
        st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Device Brand Data")

        st.dataframe(
            filtered_user,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# 13. DATA EXPLORER
# ==================================================

elif page == "Data Explorer":

    st.subheader("Data Explorer")
    st.caption("Inspect all datasets used in this dashboard.")

    st.metric("Total Datasets", len(datasets))

    for name, df in datasets.items():

        with st.expander(name):

            st.write("Dataset Shape:", df.shape)
            st.write("Column Names:", list(df.columns))

            st.dataframe(
                df.head(10),
                use_container_width=True
            )


# ==================================================
# 14. FOOTER
# ==================================================

st.divider()

st.markdown("""
<p style="text-align:center;color:#827A8D;font-size:12px;">
PhonePe Pulse Analytics | Digital Payments Dashboard | 2018–2022
</p>
""", unsafe_allow_html=True)

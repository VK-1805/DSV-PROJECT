
import os
import warnings
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px

warnings.filterwarnings("ignore")
plt.rcParams["figure.figsize"] = (10, 6)

# ---------- 1) File paths (from your message) ----------
base_paths = {
    "domestic": r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Domestic data (1).xlsx",
    "foreign":  r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Foreign data (1).xlsx",
    "hotel":    r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Telangana Tourism Hotel Tariff  (2).csv",
    "packages": r"C:\Users\koushik\OneDrive\Desktop\KLH\SECOND YEAR\SEM-1\DSV\DSV PROJECT\Telangana Tourism Packages (2).csv",
}

# output folder
OUTPUT_DIR = os.path.join(os.path.dirname(base_paths["domestic"]), "DSV_PROJECT_outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)
print("Output folder:", OUTPUT_DIR)

# ---------- 2) Helper functions ----------
def safe_read_excel(path):
    try:
        return pd.read_excel(path)
    except Exception as e:
        print(f"Error reading Excel {path}: {e}")
        return None

def safe_read_csv(path):
    try:
        return pd.read_csv(path)
    except Exception as e:
        print(f"Error reading CSV {path}: {e}")
        return None

def clean_colnames(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df

def try_parse_date(df, col_candidates):
    """Try to find a date-like column among candidates and convert to datetime."""
    for c in col_candidates:
        if c in df.columns:
            try:
                df[c] = pd.to_datetime(df[c], errors='coerce')
                return c
            except:
                pass
    return None

def ensure_numeric(df, col):
    if col not in df.columns:
        return df
    df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "").str.strip(), errors='coerce')
    return df

# ---------- 3) Load data ----------
domestic_df = safe_read_excel(base_paths["domestic"])
foreign_df  = safe_read_excel(base_paths["foreign"])
hotel_df    = safe_read_csv(base_paths["hotel"])
packages_df = safe_read_csv(base_paths["packages"])

# quick checks
dfs = dict(domestic=domestic_df, foreign=foreign_df, hotel=hotel_df, packages=packages_df)
for k,v in dfs.items():
    if v is None:
        print(f"Warning: {k} dataframe is None. Check file: {base_paths[k]}")
    else:
        print(f"{k} loaded. shape = {v.shape}")

# ---------- 4) Clean column names ----------
domestic_df = clean_colnames(domestic_df) if domestic_df is not None else None
foreign_df  = clean_colnames(foreign_df)  if foreign_df  is not None else None
hotel_df    = clean_colnames(hotel_df)    if hotel_df    is not None else None
packages_df = clean_colnames(packages_df) if packages_df is not None else None

# ---------- 5) Quick EDA & save sample tables ----------
def show_and_save_head(df, name, n=5):
    if df is None:
        return
    print(f"\n--- {name} HEAD({n}) ---")
    display = df.head(n)
    print(display.to_string(index=False))
    csv_out = os.path.join(OUTPUT_DIR, f"{name}_head.csv")
    df.head(n).to_csv(csv_out, index=False)
    print(f"Saved preview to {csv_out}")

show_and_save_head(domestic_df, "domestic")
show_and_save_head(foreign_df, "foreign")
show_and_save_head(hotel_df, "hotel")
show_and_save_head(packages_df, "packages")

# Save full cleaned copies (column-cleaned)
if domestic_df is not None: domestic_df.to_csv(os.path.join(OUTPUT_DIR, "domestic_cleaned.csv"), index=False)
if foreign_df is not None: foreign_df.to_csv(os.path.join(OUTPUT_DIR, "foreign_cleaned.csv"), index=False)
if hotel_df is not None:    hotel_df.to_csv(os.path.join(OUTPUT_DIR, "hotel_cleaned.csv"), index=False)
if packages_df is not None: packages_df.to_csv(os.path.join(OUTPUT_DIR, "packages_cleaned.csv"), index=False)

# ---------- 6) Normalize/standardize common fields (best-effort guesses) ----------
# Try to find numeric visitor/booking/price columns by common names
def find_best_column(df, candidates):
    if df is None: return None
    cols = df.columns
    for c in candidates:
        if c in cols:
            return c
    # fuzzy fallback (substring)
    for c in cols:
        for cand in candidates:
            if cand in c:
                return c
    return None

# common candidates (customize if needed)
visitor_cands = ["visitors", "no_of_visitors", "num_visitors", "number_of_visitors", "count"]
booking_cands = ["bookings", "no_of_bookings", "number_of_bookings"]
price_cands   = ["price", "cost", "tariff", "rate", "package_price", "amount", "avg_price"]

# Try detect date-like columns
date_candidates = ["date", "booking_date", "arrival_date", "month", "year"]

dom_date_col = try_parse_date(domestic_df, date_candidates) if domestic_df is not None else None
for_date_col = try_parse_date(foreign_df, date_candidates) if foreign_df is not None else None
pkg_date_col = try_parse_date(packages_df, date_candidates) if packages_df is not None else None

print("\nDetected date columns (if any):", {"domestic": dom_date_col, "foreign": for_date_col, "packages": pkg_date_col})

# Find likely numeric columns
dom_vis_col = find_best_column(domestic_df, visitor_cands)
for_vis_col = find_best_column(foreign_df, visitor_cands)
pkg_price_col = find_best_column(packages_df, price_cands)
hotel_rate_col = find_best_column(hotel_df, price_cands)

print("Likely numeric columns found:", {"dom_vis": dom_vis_col, "for_vis": for_vis_col,
                                       "pkg_price": pkg_price_col, "hotel_rate": hotel_rate_col})

# Ensure numeric conversions
if domestic_df is not None and dom_vis_col: domestic_df = ensure_numeric(domestic_df, dom_vis_col)
if foreign_df  is not None and for_vis_col: foreign_df  = ensure_numeric(foreign_df, for_vis_col)
if packages_df is not None and pkg_price_col: packages_df = ensure_numeric(packages_df, pkg_price_col)
if hotel_df is not None and hotel_rate_col: hotel_df = ensure_numeric(hotel_df, hotel_rate_col)

# ---------- 7) Analysis & Visualizations ----------

# Helper to save matplotlib figures
def save_fig(plt_obj, fname):
    fpath = os.path.join(OUTPUT_DIR, fname)
    plt_obj.savefig(fpath, bbox_inches='tight')
    print(f"Saved figure: {fpath}")

# A) Domestic vs Foreign yearly trend (if year info exists)
def add_year_col(df, date_col):
    if df is None or date_col is None: return df
    df = df.copy()
    df["year"] = pd.DatetimeIndex(df[date_col]).year
    df["month"] = pd.DatetimeIndex(df[date_col]).month
    return df

domestic_df = add_year_col(domestic_df, dom_date_col) if domestic_df is not None else domestic_df
foreign_df  = add_year_col(foreign_df, for_date_col) if foreign_df is not None else foreign_df
packages_df = add_year_col(packages_df, pkg_date_col) if packages_df is not None else packages_df

# Sum visitors by year (best-effort)
def visitors_by_year(df, vis_col):
    if df is None or vis_col is None: return None
    if "year" in df.columns:
        return df.groupby("year")[vis_col].sum().reset_index().sort_values("year")
    else:
        # fallback: sum all
        return pd.DataFrame({vis_col: [df[vis_col].sum()]})

dom_year = visitors_by_year(domestic_df, dom_vis_col)
for_year = visitors_by_year(foreign_df, for_vis_col)

# Plot yearly trend comparison if both present
if dom_year is not None and for_year is not None and "year" in dom_year.columns and "year" in for_year.columns:
    merged_year = pd.merge(dom_year, for_year, on="year", how="outer", suffixes=("_dom", "_for")).fillna(0)
    print("\nYearly visitors (merged):")
    print(merged_year.to_string(index=False))
    merged_year.to_csv(os.path.join(OUTPUT_DIR, "yearly_visitors_dom_vs_for.csv"), index=False)

    plt.figure()
    plt.plot(merged_year["year"], merged_year.iloc[:,1], label="Domestic")
    plt.plot(merged_year["year"], merged_year.iloc[:,2], label="Foreign")
    plt.title("Yearly Visitors: Domestic vs Foreign")
    plt.xlabel("Year")
    plt.ylabel("Visitors")
    plt.legend()
    plt.grid(True)
    save_fig(plt, "yearly_visitors_dom_vs_for.png")
    plt.show()
else:
    print("\nCould not create yearly trend plot (missing year or visitor columns).")
    if dom_year is not None:
        print("Domestic year summary:")
        print(dom_year.to_string(index=False))
    if for_year is not None:
        print("Foreign year summary:")
        print(for_year.to_string(index=False))

# B) Monthly trend (if month available)
def monthly_aggregate(df, vis_col):
    if df is None or vis_col is None or "month" not in df.columns: return None
    return df.groupby("month")[vis_col].sum().reset_index().sort_values("month")

dom_month = monthly_aggregate(domestic_df, dom_vis_col)
for_month = monthly_aggregate(foreign_df, for_vis_col)

if dom_month is not None:
    print("\nDomestic monthly summary:")
    print(dom_month.to_string(index=False))
    plt.figure()
    plt.plot(dom_month["month"], dom_month.iloc[:,1])
    plt.title("Domestic - Visitors by Month")
    plt.xlabel("Month")
    plt.ylabel("Visitors")
    save_fig(plt, "domestic_visitors_by_month.png")
    plt.show()

if for_month is not None:
    plt.figure()
    plt.plot(for_month["month"], for_month.iloc[:,1])
    plt.title("Foreign - Visitors by Month")
    plt.xlabel("Month")
    plt.ylabel("Visitors")
    save_fig(plt, "foreign_visitors_by_month.png")
    plt.show()

# C) Package analysis - top packages by bookings or price or frequency
if packages_df is not None:
    print("\nPackages columns:", packages_df.columns.tolist())
    # try to identify name/title column
    pkg_name = find_best_column(packages_df, ["package", "package_name", "tour", "destination", "package_title", "name"])
    pkg_price = pkg_price_col  # from earlier
    print("Using package name col:", pkg_name, "price col:", pkg_price)

    if pkg_name:
        # popularity by count
        popularity = packages_df[pkg_name].value_counts(dropna=True).reset_index().rename(columns={"index":pkg_name, pkg_name:"count"})
        top10 = popularity.head(10)
        print("\nTop 10 packages by frequency:")
        print(top10.to_string(index=False))
        top10.to_csv(os.path.join(OUTPUT_DIR, "top10_packages_by_freq.csv"), index=False)

        # bar chart
        plt.figure()
        plt.barh(top10[pkg_name].astype(str)[::-1], top10["count"][::-1])
        plt.title("Top 10 Packages (by frequency)")
        plt.xlabel("Count")
        save_fig(plt, "top10_packages_by_freq.png")
        plt.show()

    if pkg_price and pkg_name:
        # average price by package
        avg_price = packages_df.groupby(pkg_name)[pkg_price].agg(['mean','count']).reset_index().sort_values('mean', ascending=False)
        avg_price.head(10).to_csv(os.path.join(OUTPUT_DIR, "top10_packages_by_price.csv"), index=False)
        print("\nTop packages by avg price (top 10):")
        print(avg_price.head(10).to_string(index=False))

        # bar (avg price)
        top10_price = avg_price.head(10)
        plt.figure()
        plt.barh(top10_price[pkg_name].astype(str)[::-1], top10_price['mean'][::-1])
        plt.title("Top 10 Packages by Average Price")
        plt.xlabel("Average Price")
        save_fig(plt, "top10_packages_by_avg_price.png")
        plt.show()

# D) Hotel tariff analysis
if hotel_df is not None:
    print("\nHotel dataframe columns:", hotel_df.columns.tolist())
    # try to find hotel name/city columns
    hotel_name = find_best_column(hotel_df, ["hotel", "hotel_name", "name"])
    hotel_city = find_best_column(hotel_df, ["city", "location", "place"])
    hotel_rate = hotel_rate_col

    if hotel_rate:
        # average tariff by city
        if hotel_city:
            city_avg = hotel_df.groupby(hotel_city)[hotel_rate].mean().reset_index().sort_values(hotel_rate, ascending=False)
            city_avg.head(20).to_csv(os.path.join(OUTPUT_DIR, "hotel_avg_tariff_by_city.csv"), index=False)
            print("\nTop cities by avg hotel tariff (sample):")
            print(city_avg.head(10).to_string(index=False))

            plt.figure()
            top_cities = city_avg.head(10)
            plt.barh(top_cities[hotel_city].astype(str)[::-1], top_cities[hotel_rate][::-1])
            plt.title("Top 10 Cities by Average Hotel Tariff")
            plt.xlabel("Average Tariff")
            save_fig(plt, "top10_cities_by_avg_tariff.png")
            plt.show()

        # top hotels by tariff
        if hotel_name:
            top_hotels = hotel_df[[hotel_name, hotel_rate]].dropna().sort_values(hotel_rate, ascending=False).head(15)
            top_hotels.to_csv(os.path.join(OUTPUT_DIR, "top_hotels_by_tariff.csv"), index=False)
            print("\nTop hotels by tariff (sample):")
            print(top_hotels.to_string(index=False))

            plt.figure()
            plt.barh(top_hotels[hotel_name].astype(str)[::-1], top_hotels[hotel_rate][::-1])
            plt.title("Top Hotels by Tariff")
            plt.xlabel("Tariff")
            save_fig(plt, "top_hotels_by_tariff.png")
            plt.show()

# E) Pie chart: domestic vs foreign share (using totals we detected)
try:
    dom_total = domestic_df[dom_vis_col].sum() if domestic_df is not None and dom_vis_col else None
    for_total = foreign_df[for_vis_col].sum() if foreign_df is not None and for_vis_col else None
    if dom_total is not None and for_total is not None:
        df_pie = pd.DataFrame({
            "type": ["Domestic", "Foreign"],
            "visitors": [dom_total, for_total]
        })
        print("\nDomestic vs Foreign totals:")
        print(df_pie.to_string(index=False))

        # matplotlib pie
        plt.figure()
        plt.pie(df_pie["visitors"], labels=df_pie["type"], autopct="%1.1f%%", startangle=90)
        plt.title("Domestic vs Foreign Visitors (Total)")
        save_fig(plt, "domestic_vs_foreign_pie.png")
        plt.show()
    else:
        print("\nSkipping pie chart (missing totals).")
except Exception as e:
    print("Error creating pie chart:", e)

# F) Additional interactive plot (Plotly) - Monthly trend if available
try:
    if dom_month is not None and "month" in dom_month.columns:
        fig = px.line(dom_month, x="month", y=dom_month.columns[1], markers=True, title="Domestic - Monthly Visitors")
        html_path = os.path.join(OUTPUT_DIR, "domestic_monthly_plot.html")
        fig.write_html(html_path)
        print("Saved interactive domestic monthly plot:", html_path)

    if for_month is not None and "month" in for_month.columns:
        fig2 = px.line(for_month, x="month", y=for_month.columns[1], markers=True, title="Foreign - Monthly Visitors")
        html_path2 = os.path.join(OUTPUT_DIR, "foreign_monthly_plot.html")
        fig2.write_html(html_path2)
        print("Saved interactive foreign monthly plot:", html_path2)
except Exception as e:
    print("Error saving interactive plots:", e)

# ---------- 8) Final dataset merges / export ----------
# Example: merge package info with hotel by city (only if matching columns exist)
merged_note = []
if packages_df is not None and hotel_df is not None:
    # example attempt: if packages have a destination/city column and hotels have city
    pkg_city_col = find_best_column(packages_df, ["city", "destination", "place", "location"])
    hotel_city_col = find_best_column(hotel_df, ["city", "location", "place"])
    if pkg_city_col and hotel_city_col:
        merged = packages_df.merge(hotel_df, left_on=pkg_city_col, right_on=hotel_city_col, how="left", suffixes=("_pkg", "_hotel"))
        merged_path = os.path.join(OUTPUT_DIR, "packages_x_hotels_by_city.csv")
        merged.to_csv(merged_path, index=False)
        merged_note.append(f"Merged packages x hotels by city saved to {merged_path}")
        print("\nMerged packages and hotels by city saved.")
    else:
        print("\nCould not auto-merge packages and hotels (missing matching city columns).")

# save overall summary (small)
summary = {
    "domestic_rows": len(domestic_df) if domestic_df is not None else 0,
    "foreign_rows": len(foreign_df) if foreign_df is not None else 0,
    "hotel_rows": len(hotel_df) if hotel_df is not None else 0,
    "packages_rows": len(packages_df) if packages_df is not None else 0,
}
summary_df = pd.DataFrame([summary])
summary_df.to_csv(os.path.join(OUTPUT_DIR, "dataset_summary.csv"), index=False)
print("\nSummary saved:", os.path.join(OUTPUT_DIR, "dataset_summary.csv"))

# Print final note and where outputs are
print("\n\n===== Completed: Tourism Data Analysis =====")
print("All outputs (tables, CSVs, images, interactive html) are in:", OUTPUT_DIR)
if merged_note:
    for n in merged_note:
        print("-", n)

print("\nIf any plot or table is missing, it usually means the script couldn't find a column with the expected name.")
print("Open the cleaned CSVs in the outputs folder to inspect raw column names and tell me which specific columns you'd like analyzed further.")

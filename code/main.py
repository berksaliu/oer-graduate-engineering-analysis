import os
import re
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

# Portable paths: resolves repository root whether run from root or /code
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
if os.path.basename(BASE_DIR) == "code":
    BASE_DIR = os.path.dirname(BASE_DIR)

DATA_PATH = os.path.join(BASE_DIR, "data", "Public_Dataset_Open_Education_Survey_2026.xlsx")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

# 1. Load raw Excel and build clean combined column headers from Row 0
raw = pd.read_excel(DATA_PATH, sheet_name=0)
subheaders = raw.iloc[0].fillna("").astype(str).str.strip()
mainheaders = pd.Series(raw.columns).astype(str)

clean_cols = []
current_q = ""
for m, s in zip(mainheaders, subheaders):
    if not m.startswith("Unnamed:"):
        current_q = re.sub(r"Please select.*$", "", m).strip()
    if s and s.lower() != "response":
        clean_cols.append(f"{current_q} | {s}")
    else:
        clean_cols.append(current_q)

df = raw.iloc[1:].reset_index(drop=True).copy()
df.columns = clean_cols
print(f"Clean analytic dataset: {df.shape[0]} institutions, {df.shape[1]} variables")

# 2. Table 1: Dataset Schema Summary
schema_summary = pd.DataFrame({
    "column": df.columns,
    "dtype": df.dtypes.astype(str).values,
    "non_null": df.notnull().sum().values,
    "missing_pct": (df.isnull().mean() * 100).round(2).values,
    "unique_values": df.nunique().values
})
schema_summary.to_csv(os.path.join(RESULTS_DIR, "table1_dataset_schema.csv"), index=False)

# 3. Table 2: Institutional Profile (Organisation Type, Country, OE Tenure)
org_col = df.columns[0]
country_col = df.columns[2]
tenure_col = df.columns[3]

t2_org = df[org_col].fillna("Missing").value_counts().reset_index()
t2_org.columns = ["Category", "Count"]
t2_org["Variable"] = "Organisation Type"
t2_org["Pct"] = (t2_org["Count"] / len(df) * 100).round(2)

t2_country = df[country_col].fillna("Missing").value_counts().head(12).reset_index()
t2_country.columns = ["Category", "Count"]
t2_country["Variable"] = "Country (Top 12)"
t2_country["Pct"] = (t2_country["Count"] / len(df) * 100).round(2)

t2_tenure = df[tenure_col].fillna("Missing").value_counts().reset_index()
t2_tenure.columns = ["Category", "Count"]
t2_tenure["Variable"] = "OE Involvement Duration"
t2_tenure["Pct"] = (t2_tenure["Count"] / len(df) * 100).round(2)

table2 = pd.concat([t2_org, t2_country, t2_tenure], ignore_index=True)[["Variable", "Category", "Count", "Pct"]]
table2.to_csv(os.path.join(RESULTS_DIR, "table2_institutional_profile.csv"), index=False)

# 4. Tables 3 & 4: Departmental Involvement & OER Services Provided
dept_cols = df.columns[4:10]
dept_rows = [
    {
        "Department": c.split(" | ")[-1],
        "Count": df[c].notnull().sum(),
        "Pct_of_198": round(df[c].notnull().sum() / len(df) * 100, 2)
    }
    for c in dept_cols
]
pd.DataFrame(dept_rows).sort_values("Count", ascending=False).to_csv(
    os.path.join(RESULTS_DIR, "table3_respondent_departments.csv"), index=False
)

service_cols = df.columns[19:35]
service_rows = [
    {
        "OER_Service": c.split(" | ")[-1],
        "Count": df[c].notnull().sum(),
        "Pct_of_198": round(df[c].notnull().sum() / len(df) * 100, 2)
    }
    for c in service_cols
]
t3_services = pd.DataFrame(service_rows).sort_values("Count", ascending=False)
t3_services.to_csv(os.path.join(RESULTS_DIR, "table4_oer_services_provided.csv"), index=False)

# 5. Table 5: Governance, Policy, Task Force, Funding, and Recognition Summary
gov_indices = [57, 60, 73, 74, 80, 94]
gov_rows = []
for idx in gov_indices:
    col_name = df.columns[idx]
    vc = df[col_name].dropna().value_counts()
    valid_n = int(vc.sum())
    for k, v in vc.items():
        gov_rows.append({
            "Indicator": col_name[:90],
            "Response": k,
            "Count": int(v),
            "Valid_N": valid_n,
            "Valid_Pct": round(v / valid_n * 100, 2)
        })
pd.DataFrame(gov_rows).to_csv(os.path.join(RESULTS_DIR, "table5_governance_funding_rewards.csv"), index=False)

# 6. Table 6: Inferential Hypothesis Tests (Policy/Funding vs. OER Service Breadth)
active_service_cols = df.columns[20:34]
df["oer_service_breadth"] = df[active_service_cols].notnull().sum(axis=1)

tech_mask = df[org_col].astype(str).str.contains("Technical university", na=False)
comp_mask = df[org_col].astype(str).str.contains("Comprehensive institution", na=False)
u_org, p_org = stats.mannwhitneyu(
    df.loc[tech_mask, "oer_service_breadth"],
    df.loc[comp_mask, "oer_service_breadth"],
    alternative="two-sided"
)

pol_col = df.columns[57]
pol_yes = df[df[pol_col].astype(str).str.startswith("Yes", na=False)]["oer_service_breadth"]
pol_no = df[df[pol_col].astype(str).str.startswith("No", na=False)]["oer_service_breadth"]
u_pol, p_pol = stats.mannwhitneyu(pol_yes, pol_no, alternative="two-sided")

grant_col = df.columns[74]
grant_yes = df[df[grant_col].astype(str).str.startswith("Yes", na=False)]["oer_service_breadth"]
grant_no = df[df[grant_col].astype(str).str.startswith("No", na=False)]["oer_service_breadth"]
u_grant, p_grant = stats.mannwhitneyu(grant_yes, grant_no, alternative="two-sided")

rew_col = df.columns[80]
ct_pol_rew = pd.crosstab(df[pol_col].dropna(), df[rew_col].dropna())
chi2_pr, p_chi2_pr, dof_pr, _ = stats.chi2_contingency(ct_pol_rew)

inferential_summary = pd.DataFrame([
    {
        "Hypothesis_Test": "OER Service Breadth: Technical vs. Comprehensive Universities",
        "Test": "Mann-Whitney U",
        "Group1_N_Median_Mean": f"n={len(df.loc[tech_mask])}, Med={df.loc[tech_mask, 'oer_service_breadth'].median():.1f}, Mean={df.loc[tech_mask, 'oer_service_breadth'].mean():.2f}",
        "Group2_N_Median_Mean": f"n={len(df.loc[comp_mask])}, Med={df.loc[comp_mask, 'oer_service_breadth'].median():.1f}, Mean={df.loc[comp_mask, 'oer_service_breadth'].mean():.2f}",
        "Statistic": round(float(u_org), 3),
        "p_value": round(float(p_org), 5)
    },
    {
        "Hypothesis_Test": "OER Service Breadth: OE Policy (Yes vs. No)",
        "Test": "Mann-Whitney U",
        "Group1_N_Median_Mean": f"n={len(pol_yes)}, Med={pol_yes.median():.1f}, Mean={pol_yes.mean():.2f}",
        "Group2_N_Median_Mean": f"n={len(pol_no)}, Med={pol_no.median():.1f}, Mean={pol_no.mean():.2f}",
        "Statistic": round(float(u_pol), 3),
        "p_value": round(float(p_pol), 5)
    },
    {
        "Hypothesis_Test": "OER Service Breadth: OER Seed Funding/Grants (Yes vs. No)",
        "Test": "Mann-Whitney U",
        "Group1_N_Median_Mean": f"n={len(grant_yes)}, Med={grant_yes.median():.1f}, Mean={grant_yes.mean():.2f}",
        "Group2_N_Median_Mean": f"n={len(grant_no)}, Med={grant_no.median():.1f}, Mean={grant_no.mean():.2f}",
        "Statistic": round(float(u_grant), 3),
        "p_value": round(float(p_grant), 5)
    },
    {
        "Hypothesis_Test": "Association: Institutional OE Policy x Recognition/Rewards",
        "Test": f"Chi-square (dof={dof_pr})",
        "Group1_N_Median_Mean": f"Total valid N={ct_pol_rew.values.sum()}",
        "Group2_N_Median_Mean": "Contingency table",
        "Statistic": round(float(chi2_pr), 3),
        "p_value": round(float(p_chi2_pr), 5)
    }
])
inferential_summary.to_csv(os.path.join(RESULTS_DIR, "table6_inferential_tests.csv"), index=False)

# 7. Generate 300-DPI Publication Figures (with wrapped labels & unclipped titles)
plt.rcParams.update({"font.size": 10, "figure.dpi": 300})

# Figure 1: Top OER Services Provided Across Institutions
fig1_data = t3_services[~t3_services["OER_Service"].isin(["None of the above", "Other (please specify)"])].sort_values("Count")
fig1_labels = [textwrap.fill(lbl, 42) for lbl in fig1_data["OER_Service"]]

fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(fig1_labels, fig1_data["Pct_of_198"], color="#2b5c8f")
ax.set_xlabel("Percentage of Surveyed Institutions (N = 198)")
fig.suptitle("Figure 1. Institutional Provision of Open Educational Resource (OER) Services", fontsize=11.5, fontweight="bold", y=0.98)
ax.set_xlim(0, max(fig1_data["Pct_of_198"]) + 14)
for bar, cnt in zip(bars, fig1_data["Count"]):
    ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2, f"{bar.get_width():.1f}% (n={cnt})", va="center", fontsize=8.5)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "figure1_oer_services.png"), dpi=300, bbox_inches="tight", pad_inches=0.2)
plt.close()

# Figure 2: Skill Barriers (Reasons for Limited or Absent OER Skills)
barrier_cols = df.columns[51:56]
b_rows = [{"Barrier": c.split(" | ")[-1], "Count": df[c].notnull().sum(), "Pct": df[c].notnull().sum() / len(df) * 100} for c in barrier_cols]
b_df = pd.DataFrame(b_rows).sort_values("Pct")
b_labels = [textwrap.fill(lbl, 35) for lbl in b_df["Barrier"]]

fig, ax = plt.subplots(figsize=(9, 4.2))
bars = ax.barh(b_labels, b_df["Pct"], color="#b85d3b")
ax.set_xlabel("Percentage of Surveyed Institutions (N = 198)")
fig.suptitle("Figure 2. Primary Institutional Barriers to OER Skill Capacity", fontsize=11.5, fontweight="bold", y=0.98)
ax.set_xlim(0, max(b_df["Pct"]) + 10)
for bar, cnt in zip(bars, b_df["Count"]):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height()/2, f"{bar.get_width():.1f}% (n={cnt})", va="center", fontsize=9)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "figure2_skill_barriers.png"), dpi=300, bbox_inches="tight", pad_inches=0.2)
plt.close()

# Figure 3: Boxplot of OER Service Breadth by Policy & Funding Status
fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.2), sharey=True)
axes[0].boxplot(
    [pol_yes.dropna(), pol_no.dropna()],
    tick_labels=["Has OE Policy", "No OE Policy"],
    patch_artist=True,
    boxprops=dict(facecolor="#4a7c59", alpha=0.75)
)
axes[0].set_title(f"A. By Institutional OE Policy\n(Mann-Whitney p = {p_pol:.4f})")
axes[0].set_ylabel("Number of Active OER Services (0-14)")

axes[1].boxplot(
    [grant_yes.dropna(), grant_no.dropna()],
    tick_labels=["Has Seed Funding", "No Seed Funding"],
    patch_artist=True,
    boxprops=dict(facecolor="#3b6998", alpha=0.75)
)
axes[1].set_title(f"B. By OER Seed Funding / Grants\n(Mann-Whitney p = {p_grant:.4f})")

fig.suptitle("Figure 3. OER Service Breadth Across Institutional Governance and Funding Regimes", fontsize=11.5, fontweight="bold", y=1.02)
plt.tight_layout()
plt.savefig(os.path.join(RESULTS_DIR, "figure3_service_breadth_comparisons.png"), dpi=300, bbox_inches="tight", pad_inches=0.2)
plt.close()

print("Reproducible analysis complete. Outputs saved to:", RESULTS_DIR)
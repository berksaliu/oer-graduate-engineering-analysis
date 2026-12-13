# Open Educational Resources (OER) in Higher Education and Engineering Curricula

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/berksaliu/oer-graduate-engineering-analysis/blob/main/code/OER_Engineering_Analysis.ipynb)

Reproducible quantitative analysis of institutional OER adoption, governance policies, funding regimes, and departmental skill barriers across 198 European higher education institutions (`Public_Dataset_Open_Education_Survey_2026.xlsx`, Zenodo `doi:10.5281/zenodo.24528982`).

## Repository Structure
- `/data`: Raw Zenodo survey dataset (`N = 198` institutions, `116` variables).
- `/code`: Standalone Python script (`main.py`) and interactive notebook (`OER_Engineering_Analysis.ipynb`).
- `/results`: Generated summary tables (`table1`–`table6`) and 300-DPI figures (`figure1`–`figure3`).

## Key Visual Outputs

### Institutional Provision of OER Services
![Figure 1: Institutional Provision of OER Services](results/figure1_oer_services.png)

### Primary Institutional Barriers to OER Skill Capacity
![Figure 2: Primary Institutional Barriers to OER Skill Capacity](results/figure2_skill_barriers.png)

### OER Service Breadth Across Governance and Funding Regimes
![Figure 3: OER Service Breadth Across Governance and Funding Regimes](results/figure3_service_breadth_comparisons.png)

## How to Run
1. Click the **Open in Colab** badge above, or clone this repository locally.
2. Install dependencies: `pip install pandas numpy scipy matplotlib openpyxl`
3. Run `python code/main.py` to regenerate all CSV tables and PNG figures in `/results`.
